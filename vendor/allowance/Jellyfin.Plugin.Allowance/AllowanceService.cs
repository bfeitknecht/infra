using System;
using System.Collections.Concurrent;
using System.Collections.Generic;
using System.Linq;
using System.Threading;
using System.Threading.Tasks;
using Jellyfin.Data.Enums;
using Jellyfin.Plugin.Allowance.Configuration;
using MediaBrowser.Controller.Entities;
using MediaBrowser.Controller.Library;
using MediaBrowser.Controller.Session;
using MediaBrowser.Model.Session;
using Microsoft.Extensions.Hosting;
using Microsoft.Extensions.Logging;

namespace Jellyfin.Plugin.Allowance;

/// <summary>
/// Counts watching time every few seconds and enforces each user's allowance.
/// </summary>
public sealed class AllowanceService : IHostedService, IDisposable
{
    /// <summary>How often sessions are checked.</summary>
    public static readonly TimeSpan Tick = TimeSpan.FromSeconds(5);

    private static readonly TimeSpan MaxStep = TimeSpan.FromSeconds(15);
    private static readonly TimeSpan StaleAfter = TimeSpan.FromSeconds(75);
    private static readonly TimeSpan ResendStopAfter = TimeSpan.FromSeconds(20);
    private static readonly TimeSpan SignOutAfter = TimeSpan.FromSeconds(60);

    private readonly ISessionManager _sessions;
    private readonly ILibraryManager _library;
    private readonly UsageStore _store;
    private readonly ILogger<AllowanceService> _logger;
    private static readonly TimeSpan SendTimeout = TimeSpan.FromSeconds(5);
    private static readonly TimeSpan GateWait = TimeSpan.FromSeconds(10);

    // All of these are only touched while holding _gate.
    private readonly ConcurrentDictionary<string, SessionState> _state = new();
    private readonly Dictionary<Guid, string> _graceDay = new();
    private readonly SemaphoreSlim _gate = new(1, 1);
    private Timer? _timer;
    private DateTime _lastTickUtc = DateTime.MinValue;
    private DateTime _lastSaveUtc = DateTime.MinValue;

    /// <summary>
    /// Initializes a new instance of the <see cref="AllowanceService"/> class.
    /// </summary>
    /// <param name="sessions">Session manager.</param>
    /// <param name="library">Library manager.</param>
    /// <param name="store">Usage store.</param>
    /// <param name="logger">Logger.</param>
    public AllowanceService(ISessionManager sessions, ILibraryManager library, UsageStore store, ILogger<AllowanceService> logger)
    {
        _sessions = sessions;
        _library = library;
        _store = store;
        _logger = logger;
    }

    /// <summary>Gets the current local time. Replaceable so the clock can be tested.</summary>
    public Func<DateTime> LocalNow { get; set; } = () => DateTime.Now;

    /// <inheritdoc />
    public Task StartAsync(CancellationToken cancellationToken)
    {
        _sessions.PlaybackStart += OnPlaybackStart;
        _timer = new Timer(_ => _ = RunTickAsync(), null, Tick, Tick);
        _logger.LogInformation("Allowance is keeping time");
        return Task.CompletedTask;
    }

    /// <inheritdoc />
    public Task StopAsync(CancellationToken cancellationToken)
    {
        _sessions.PlaybackStart -= OnPlaybackStart;
        _timer?.Change(Timeout.Infinite, Timeout.Infinite);
        _store.Save(TodayKey());
        return Task.CompletedTask;
    }

    /// <inheritdoc />
    public void Dispose()
    {
        _timer?.Dispose();
        _gate.Dispose();
    }

    /// <summary>Gets the settings, with every rule normalised.</summary>
    /// <returns>Settings.</returns>
    public static PluginConfiguration Config()
    {
        var config = Plugin.Instance?.Configuration ?? new PluginConfiguration();
        foreach (var r in config.Rules)
        {
            AllowanceMath.Normalize(r);
        }

        return config;
    }

    /// <summary>Gets today's allowance-day key.</summary>
    /// <returns>yyyy-MM-dd.</returns>
    public string TodayKey() => AllowanceMath.Key(AllowanceMath.AllowanceDay(LocalNow(), Config().DayStartsAtHour));

    /// <summary>Works out where a user stands right now.</summary>
    /// <param name="rule">Their rule.</param>
    /// <returns>The standing.</returns>
    public Standing StandingFor(UserRule rule)
    {
        var config = Config();
        var now = LocalNow();
        var day = AllowanceMath.AllowanceDay(now, config.DayStartsAtHour);
        var key = AllowanceMath.Key(day);
        var allowed = AllowanceMath.MinutesFor(rule, day);
        var (used, bonus) = _store.With(rule.UserId, key, false, d => (d.Seconds, d.BonusMinutes));
        var bed = AllowanceMath.InBedtime(rule, now);
        var left = allowed < 0 ? double.PositiveInfinity : ((allowed + bonus) * 60.0) - used;
        return new Standing
        {
            DayKey = key,
            AllowedMinutes = allowed,
            BonusMinutes = bonus,
            UsedSeconds = used,
            SecondsLeft = left,
            Bedtime = bed,
            BedtimeEnds = bed ? AllowanceMath.BedtimeEnds(rule, now) : null,
            NextDayStarts = NextPlayable(rule, day.AddDays(1).AddHours(Math.Clamp(config.DayStartsAtHour, 0, 23)))
        };
    }

    // If tomorrow's allowance starts during bedtime, the time to tell them is the wake-up time.
    private static DateTime NextPlayable(UserRule rule, DateTime next)
        => AllowanceMath.InBedtime(rule, next) ? AllowanceMath.BedtimeEnds(rule, next) : next;

    /// <summary>Adds (or takes away) minutes for today.</summary>
    /// <param name="userId">User.</param>
    /// <param name="minutes">Minutes.</param>
    public void AddBonus(Guid userId, int minutes)
    {
        if (!_gate.Wait(GateWait))
        {
            throw new TimeoutException("Allowance is busy; try again.");
        }

        try
        {
            AddBonusCore(userId, minutes);
        }
        finally
        {
            _gate.Release();
        }
    }

    /// <summary>Clears today's counted time for a user.</summary>
    /// <param name="userId">User.</param>
    public void ResetToday(Guid userId)
    {
        if (!_gate.Wait(GateWait))
        {
            throw new TimeoutException("Allowance is busy; try again.");
        }

        try
        {
            ResetTodayCore(userId);
        }
        finally
        {
            _gate.Release();
        }
    }

    private void AddBonusCore(Guid userId, int minutes)
    {
        var key = TodayKey();
        _store.With(userId, key, true, d =>
        {
            d.BonusMinutes = Math.Clamp(d.BonusMinutes + minutes, -24 * 60, 24 * 60);
            d.Warned.Clear();
            return 0;
        });
        foreach (var s in _state.Values.Where(s => s.UserId == userId))
        {
            s.ClearStop();
            s.GraceItemId = null;
        }

        _store.Save(key);
    }

    private void ResetTodayCore(Guid userId)
    {
        var key = TodayKey();
        _store.With(userId, key, true, d =>
        {
            d.Seconds = 0;
            d.BonusMinutes = 0;
            d.Warned.Clear();
            return 0;
        });
        _graceDay.Remove(userId);
        foreach (var s in _state.Values.Where(s => s.UserId == userId))
        {
            s.ClearStop();
            s.GraceItemId = null;
        }

        _store.Save(key);
    }

    /// <summary>Gets a user's counted seconds for recent days, oldest first.</summary>
    /// <param name="userId">User.</param>
    /// <param name="days">How many days.</param>
    /// <returns>Day keys and seconds.</returns>
    public (string[] Days, double[] Seconds) History(Guid userId, int days)
    {
        var today = AllowanceMath.AllowanceDay(LocalNow(), Config().DayStartsAtHour);
        var keys = Enumerable.Range(0, days).Select(i => AllowanceMath.Key(today.AddDays(i - days + 1))).ToArray();
        return (keys, _store.History(userId, keys));
    }

    /// <summary>Gets the sessions currently playing something for a user.</summary>
    /// <param name="userId">User.</param>
    /// <returns>Sessions.</returns>
    public IEnumerable<SessionInfo> PlayingSessions(Guid userId)
    {
        var nowUtc = DateTime.UtcNow;
        return _sessions.Sessions.Where(s => s.UserId == userId && s.NowPlayingItem != null && nowUtc - s.LastPlaybackCheckIn < StaleAfter);
    }

    /// <summary>Runs one check now (used by the timer, and by tests).</summary>
    /// <returns>A task.</returns>
    public async Task RunTickAsync()
    {
        if (!await _gate.WaitAsync(0).ConfigureAwait(false))
        {
            return;
        }

        try
        {
            await TickCoreAsync().ConfigureAwait(false);
        }
        catch (Exception ex)
        {
            _logger.LogError(ex, "Allowance check failed");
        }
        finally
        {
            _gate.Release();
        }
    }

    private async Task TickCoreAsync()
    {
        var nowUtc = DateTime.UtcNow;
        var step = _lastTickUtc == DateTime.MinValue ? TimeSpan.Zero : nowUtc - _lastTickUtc;
        if (step < TimeSpan.Zero)
        {
            step = TimeSpan.Zero;
        }

        if (step > MaxStep)
        {
            step = MaxStep;
        }

        _lastTickUtc = nowUtc;
        var config = Config();
        var rules = config.Rules.Where(r => r.Enabled && r.UserId != Guid.Empty)
            .GroupBy(r => r.UserId).ToDictionary(g => g.Key, g => g.First());

        var live = new HashSet<string>();
        foreach (var userGroup in _sessions.Sessions
                     .Where(s => s.NowPlayingItem != null && nowUtc - s.LastPlaybackCheckIn < StaleAfter && rules.ContainsKey(s.UserId))
                     .GroupBy(s => s.UserId))
        {
            var rule = rules[userGroup.Key];
            var playing = userGroup.ToList();
            foreach (var s in playing)
            {
                live.Add(s.Id);
            }

            var counting = playing.Where(s => !(s.PlayState?.IsPaused ?? false) && Counts(rule, s.FullNowPlayingItem)).ToList();
            var key = TodayKey();
            if (counting.Count > 0 && step > TimeSpan.Zero)
            {
                // Two devices at once still count once: this is time, not views.
                _store.With(rule.UserId, key, true, d => d.Seconds += step.TotalSeconds);
            }

            var standing = StandingFor(rule);

            // Warnings, while there's still time and it isn't bedtime.
            if (!standing.Bedtime && counting.Count > 0 && !double.IsPositiveInfinity(standing.SecondsLeft))
            {
                var warn = _store.With(rule.UserId, key, true, d => AllowanceMath.ShouldWarn(rule.WarnAtMinutes, d.Warned, standing.SecondsLeft));
                if (warn)
                {
                    foreach (var s in counting)
                    {
                        await MessageAsync(s, AllowanceMath.Say(standing.SecondsLeft) + " of screen time left today.").ConfigureAwait(false);
                    }
                }
            }

            var outOfTime = standing.SecondsLeft <= 0;
            foreach (var s in playing)
            {
                var st = _state.GetOrAdd(s.Id, _ => new SessionState { UserId = rule.UserId });
                var itemId = s.NowPlayingItem!.Id;
                var countsHere = Counts(rule, s.FullNowPlayingItem);
                var blocked = standing.Bedtime || (outOfTime && countsHere);
                if (!blocked)
                {
                    st.WasPlayingItem = itemId;
                    st.ClearStop();
                    continue;
                }

                // Grace: let the thing that was already on (and playing, not paused) when time ran out
                // finish, up to the cap. Once a day per person, whatever the number of devices.
                var usedGrace = _graceDay.TryGetValue(rule.UserId, out var gd) && gd == standing.DayKey;
                if (rule.Grace == GraceMode.FinishCurrent && !usedGrace && counting.Contains(s) && st.WasPlayingItem == itemId && st.StopSentUtc == null)
                {
                    _graceDay[rule.UserId] = standing.DayKey;
                    st.GraceItemId = itemId;
                    st.GraceUntilUtc = nowUtc.AddMinutes(rule.GraceCapMinutes);
                    await MessageAsync(s, (standing.Bedtime ? "It's bedtime." : "That's today's screen time used up.") + " You can finish this one, then it stops.").ConfigureAwait(false);
                }

                if (st.GraceItemId == itemId && nowUtc < st.GraceUntilUtc)
                {
                    continue;
                }

                st.WasPlayingItem = null;
                await StopAsync(s, st, rule, standing, nowUtc).ConfigureAwait(false);
            }
        }

        foreach (var gone in _state.Keys.Where(k => !live.Contains(k)).ToList())
        {
            if (_state.TryGetValue(gone, out var st))
            {
                // Forget the item and any pending stop. Grace is remembered per person in _graceDay.
                st.WasPlayingItem = null;
                st.ClearStop();
                if (!(st.GraceItemId.HasValue && DateTime.UtcNow < st.GraceUntilUtc))
                {
                    _state.TryRemove(gone, out _);
                }
            }
        }

        if (nowUtc - _lastSaveUtc > TimeSpan.FromSeconds(30))
        {
            _lastSaveUtc = nowUtc;
            _store.Save(TodayKey());
        }
    }

    private async Task StopAsync(SessionInfo s, SessionState st, UserRule rule, Standing standing, DateTime nowUtc)
    {
        if (st.StopSentUtc == null)
        {
            st.StopSentUtc = nowUtc;
            st.LastStopUtc = nowUtc;
            var why = standing.Bedtime
                ? "It's bedtime. Screen time is back at " + AllowanceMath.Clock(standing.BedtimeEnds!.Value) + "."
                : "That's all the screen time for today. More at " + AllowanceMath.Clock(standing.NextDayStarts) + ".";
            await MessageAsync(s, why).ConfigureAwait(false);
            await SendStopAsync(s).ConfigureAwait(false);
            _logger.LogInformation("Allowance stopped playback for {User} on {Device}", s.UserName, s.DeviceName);
            return;
        }

        if (nowUtc - st.LastStopUtc >= ResendStopAfter)
        {
            st.LastStopUtc = nowUtc;
            await SendStopAsync(s).ConfigureAwait(false);
        }

        if (rule.SignOutIfIgnored && !st.SignedOut && nowUtc - st.StopSentUtc >= SignOutAfter)
        {
            st.SignedOut = true;
            _logger.LogWarning("Allowance: {Device} kept playing for {User} after being told to stop; signing the user out", s.DeviceName, s.UserName);
            try
            {
                await _sessions.RevokeUserTokens(s.UserId, null!).ConfigureAwait(false);
            }
            catch (Exception ex)
            {
                _logger.LogError(ex, "Allowance could not sign {User} out", s.UserName);
            }
        }
    }

    private async Task SendStopAsync(SessionInfo s)
    {
        try
        {
            using var cts = new CancellationTokenSource(SendTimeout);
            await _sessions.SendPlaystateCommand(null!, s.Id, new PlaystateRequest { Command = PlaystateCommand.Stop }, cts.Token).ConfigureAwait(false);
        }
        catch (Exception ex)
        {
            _logger.LogWarning(ex, "Allowance could not send stop to {Device}", s.DeviceName);
        }
    }

    private async Task MessageAsync(SessionInfo s, string text)
    {
        try
        {
            using var cts = new CancellationTokenSource(SendTimeout);
            await _sessions.SendMessageCommand(null!, s.Id, new MessageCommand { Header = "Screen time", Text = text, TimeoutMs = 10000 }, cts.Token).ConfigureAwait(false);
        }
        catch (Exception ex)
        {
            _logger.LogDebug(ex, "Allowance could not show a message on {Device}", s.DeviceName);
        }
    }

    private bool Counts(UserRule rule, BaseItem? item)
    {
        if (item == null)
        {
            return true;
        }

        if (item.MediaType == MediaType.Audio && !rule.CountMusic)
        {
            return false;
        }

        if (item.MediaType == MediaType.Photo || item.MediaType == MediaType.Book)
        {
            return false;
        }

        if (rule.FreeLibraryIds.Count > 0)
        {
            try
            {
                if (_library.GetCollectionFolders(item).Any(f => rule.FreeLibraryIds.Contains(f.Id)))
                {
                    return false;
                }
            }
            catch (Exception ex)
            {
                _logger.LogDebug(ex, "Allowance could not find the library for {Item}", item.Name);
            }
        }

        return true;
    }

    private void OnPlaybackStart(object? sender, PlaybackProgressEventArgs e)
    {
        var session = e.Session;
        if (session == null)
        {
            return;
        }

        var rule = Config().Rules.FirstOrDefault(r => r.Enabled && r.UserId == session.UserId);
        if (rule == null)
        {
            return;
        }

        _ = Task.Run(async () =>
        {
            if (!await _gate.WaitAsync(GateWait).ConfigureAwait(false))
            {
                return;
            }

            try
            {
                var standing = StandingFor(rule);
                var counts = Counts(rule, e.Item);
                var st = _state.GetOrAdd(session.Id, _ => new SessionState { UserId = rule.UserId });
                var itemId = e.Item?.Id ?? Guid.Empty;
                if (st.GraceItemId.HasValue && st.GraceItemId.Value == itemId && DateTime.UtcNow < st.GraceUntilUtc)
                {
                    return;
                }

                // A restart of what was already on (a seek or an audio change can do that): the next
                // check decides, so a grace that's due isn't lost.
                if (st.WasPlayingItem == itemId && st.StopSentUtc == null)
                {
                    return;
                }

                if (standing.Bedtime || (counts && standing.SecondsLeft <= 0))
                {
                    st.ClearStop();
                    await StopAsync(session, st, rule, standing, DateTime.UtcNow).ConfigureAwait(false);
                }
                else if (counts && rule.ShowLeftOnStart && !double.IsPositiveInfinity(standing.SecondsLeft))
                {
                    await MessageAsync(session, AllowanceMath.Say(standing.SecondsLeft) + " of screen time left today.").ConfigureAwait(false);
                }
            }
            catch (Exception ex)
            {
                _logger.LogError(ex, "Allowance start check failed");
            }
            finally
            {
                _gate.Release();
            }
        });
    }

    private sealed class SessionState
    {
        public Guid UserId { get; set; }

        public Guid? WasPlayingItem { get; set; }

        public Guid? GraceItemId { get; set; }

        public DateTime GraceUntilUtc { get; set; }

        public DateTime? StopSentUtc { get; set; }

        public DateTime LastStopUtc { get; set; }

        public bool SignedOut { get; set; }

        public void ClearStop()
        {
            StopSentUtc = null;
            SignedOut = false;
        }
    }
}

/// <summary>
/// Where a user stands right now.
/// </summary>
public class Standing
{
    /// <summary>Gets or sets the allowance day.</summary>
    public string DayKey { get; set; } = string.Empty;

    /// <summary>Gets or sets today's minutes, or -1 for no limit.</summary>
    public int AllowedMinutes { get; set; }

    /// <summary>Gets or sets today's bonus minutes.</summary>
    public int BonusMinutes { get; set; }

    /// <summary>Gets or sets seconds counted today.</summary>
    public double UsedSeconds { get; set; }

    /// <summary>Gets or sets seconds left (infinite with no limit).</summary>
    public double SecondsLeft { get; set; }

    /// <summary>Gets or sets a value indicating whether it is bedtime.</summary>
    public bool Bedtime { get; set; }

    /// <summary>Gets or sets when bedtime ends.</summary>
    public DateTime? BedtimeEnds { get; set; }

    /// <summary>Gets or sets when the next day's allowance starts.</summary>
    public DateTime NextDayStarts { get; set; }
}
