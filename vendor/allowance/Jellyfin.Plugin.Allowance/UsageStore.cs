using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text.Json;
using System.Threading;
using MediaBrowser.Common.Configuration;
using Microsoft.Extensions.Logging;

namespace Jellyfin.Plugin.Allowance;

/// <summary>
/// One user's record for one allowance day.
/// </summary>
public class DayUsage
{
    /// <summary>Gets or sets seconds of counted watching.</summary>
    public double Seconds { get; set; }

    /// <summary>Gets or sets bonus minutes given (or taken, if negative) by a parent.</summary>
    public int BonusMinutes { get; set; }

    /// <summary>Gets or sets the warning marks already shown today.</summary>
    public List<int> Warned { get; set; } = new();
}

/// <summary>
/// Keeps watching time per user per day, saved as JSON in the plugin's data folder.
/// </summary>
public class UsageStore
{
    private const int KeepDays = 60;
    private readonly object _lock = new();
    private readonly object _fileLock = new();
    private readonly ILogger<UsageStore> _logger;
    private readonly string _path;
    private Dictionary<Guid, Dictionary<string, DayUsage>> _data = new();
    private bool _dirty;
    private bool _loadFailed;

    /// <summary>
    /// Initializes a new instance of the <see cref="UsageStore"/> class.
    /// </summary>
    /// <param name="paths">Server paths.</param>
    /// <param name="logger">Logger.</param>
    public UsageStore(IApplicationPaths paths, ILogger<UsageStore> logger)
    {
        _logger = logger;
        var folder = Path.Combine(paths.PluginConfigurationsPath, "Allowance");
        Directory.CreateDirectory(folder);
        _path = Path.Combine(folder, "usage.json");
        Load();
    }

    /// <summary>Runs an action on a user's record for a day, under the store's lock.</summary>
    /// <typeparam name="T">Result type.</typeparam>
    /// <param name="userId">User.</param>
    /// <param name="dayKey">Day, as yyyy-MM-dd.</param>
    /// <param name="change">True if the action changes the record.</param>
    /// <param name="action">The action.</param>
    /// <returns>The action's result.</returns>
    public T With<T>(Guid userId, string dayKey, bool change, Func<DayUsage, T> action)
    {
        lock (_lock)
        {
            if (!_data.TryGetValue(userId, out var days))
            {
                days = new Dictionary<string, DayUsage>();
                _data[userId] = days;
            }

            if (!days.TryGetValue(dayKey, out var day))
            {
                day = new DayUsage();
                days[dayKey] = day;
            }

            if (change)
            {
                _dirty = true;
            }

            return action(day);
        }
    }

    /// <summary>Gets a copy of a user's counted seconds on each of the given days.</summary>
    /// <param name="userId">User.</param>
    /// <param name="dayKeys">Days.</param>
    /// <returns>Seconds per day, in the same order.</returns>
    public double[] History(Guid userId, IReadOnlyList<string> dayKeys)
    {
        lock (_lock)
        {
            var result = new double[dayKeys.Count];
            if (_data.TryGetValue(userId, out var days))
            {
                for (var i = 0; i < dayKeys.Count; i++)
                {
                    if (days.TryGetValue(dayKeys[i], out var d))
                    {
                        result[i] = d.Seconds;
                    }
                }
            }

            return result;
        }
    }

    /// <summary>Writes the file if anything changed.</summary>
    /// <param name="today">Today's key, used to drop old days.</param>
    public void Save(string today)
    {
        string json;
        lock (_lock)
        {
            if (!_dirty)
            {
                return;
            }

            if (_loadFailed)
            {
                // The file exists but couldn't be read: never overwrite it with less.
                Load();
                if (_loadFailed)
                {
                    return;
                }
            }

            var cutoff = DateTime.ParseExact(today, "yyyy-MM-dd", CultureInfo.InvariantCulture).AddDays(-KeepDays).ToString("yyyy-MM-dd", CultureInfo.InvariantCulture);
            foreach (var days in _data.Values)
            {
                foreach (var old in days.Keys.Where(k => string.CompareOrdinal(k, cutoff) < 0).ToList())
                {
                    days.Remove(old);
                }
            }

            json = JsonSerializer.Serialize(_data);
            _dirty = false;
        }

        try
        {
            lock (_fileLock)
            {
                var tmp = _path + ".tmp";
                File.WriteAllText(tmp, json);
                File.Move(tmp, _path, true);
            }
        }
        catch (Exception ex)
        {
            _logger.LogError(ex, "Allowance could not save its usage file");
            lock (_lock)
            {
                _dirty = true;
            }
        }
    }

    private void Load()
    {
        // Called from the constructor, and again from Save (under _lock) if the first read failed.
        if (!File.Exists(_path))
        {
            _loadFailed = false;
            return;
        }

        for (var attempt = 0; attempt < 3; attempt++)
        {
            try
            {
                var loaded = JsonSerializer.Deserialize<Dictionary<Guid, Dictionary<string, DayUsage>>>(File.ReadAllText(_path)) ?? new();
                foreach (var (user, days) in loaded)
                {
                    // Keep anything counted before the file was read.
                    if (_data.TryGetValue(user, out var mine))
                    {
                        foreach (var (key, day) in mine)
                        {
                            if (days.TryGetValue(key, out var old))
                            {
                                old.Seconds += day.Seconds;
                                old.BonusMinutes += day.BonusMinutes;
                            }
                            else
                            {
                                days[key] = day;
                            }
                        }
                    }
                }

                foreach (var (user, mine) in _data)
                {
                    loaded.TryAdd(user, mine);
                }

                _data = loaded;
                _loadFailed = false;
                return;
            }
            catch (JsonException ex)
            {
                _logger.LogError(ex, "Allowance's usage file is damaged; keeping it as usage.bad.json and starting a fresh one");
                try
                {
                    File.Copy(_path, Path.ChangeExtension(_path, ".bad.json"), true);
                }
                catch (IOException)
                {
                }

                _loadFailed = false;
                return;
            }
            catch (Exception ex) when (ex is IOException || ex is UnauthorizedAccessException)
            {
                _logger.LogWarning(ex, "Allowance couldn't read its usage file (attempt {Attempt})", attempt + 1);
                Thread.Sleep(200);
            }
        }

        _loadFailed = true;
    }
}
