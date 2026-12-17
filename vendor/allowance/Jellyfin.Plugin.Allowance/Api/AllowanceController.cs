using System;
using System.Collections.Generic;
using System.Linq;
using System.Net.Mime;
using MediaBrowser.Controller.Library;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc;

namespace Jellyfin.Plugin.Allowance.Api;

/// <summary>
/// The admin dashboard's view of everyone's allowance, plus the parent's buttons.
/// </summary>
[ApiController]
[Route("Allowance")]
[Authorize(Policy = "RequiresElevation")]
[Produces(MediaTypeNames.Application.Json)]
public class AllowanceController : ControllerBase
{
    private readonly AllowanceService _service;
    private readonly IUserManager _users;

    /// <summary>
    /// Initializes a new instance of the <see cref="AllowanceController"/> class.
    /// </summary>
    /// <param name="service">The allowance service.</param>
    /// <param name="users">User manager.</param>
    public AllowanceController(AllowanceService service, IUserManager users)
    {
        _service = service;
        _users = users;
    }

    /// <summary>Where everyone with an allowance stands today.</summary>
    /// <param name="days">Days of history (1 to 60).</param>
    /// <returns>One entry per rule.</returns>
    [HttpGet("Status")]
    [ProducesResponseType(StatusCodes.Status200OK)]
    public ActionResult<IEnumerable<UserStatus>> GetStatus([FromQuery] int days = 7)
    {
        days = Math.Clamp(days, 1, 60);
        var config = AllowanceService.Config();
        var list = new List<UserStatus>();
        foreach (var rule in config.Rules.Where(r => r.UserId != Guid.Empty))
        {
            var user = _users.GetUserById(rule.UserId);
            var st = _service.StandingFor(rule);
            var (keys, secs) = _service.History(rule.UserId, days);
            list.Add(new UserStatus
            {
                UserId = rule.UserId,
                Name = user?.Username ?? "(deleted user)",
                Enabled = rule.Enabled,
                AllowedMinutes = st.AllowedMinutes,
                BonusMinutes = st.BonusMinutes,
                UsedSeconds = Math.Round(st.UsedSeconds),
                SecondsLeft = double.IsPositiveInfinity(st.SecondsLeft) ? null : Math.Round(st.SecondsLeft),
                Bedtime = st.Bedtime,
                BedtimeEnds = st.BedtimeEnds?.ToString("h:mm tt", System.Globalization.CultureInfo.InvariantCulture),
                NextDayStarts = st.NextDayStarts.ToString("h:mm tt", System.Globalization.CultureInfo.InvariantCulture),
                Day = st.DayKey,
                NowPlaying = _service.PlayingSessions(rule.UserId).Select(s => new NowPlaying
                {
                    Device = s.DeviceName,
                    Client = s.Client,
                    Title = s.NowPlayingItem?.SeriesName is { Length: > 0 } series ? series + ": " + s.NowPlayingItem.Name : s.NowPlayingItem?.Name ?? string.Empty,
                    Paused = s.PlayState?.IsPaused ?? false
                }).ToList(),
                History = keys.Select((k, i) => new DayTotal { Day = k, Minutes = Math.Round(secs[i] / 60.0, 1) }).ToList()
            });
        }

        return list;
    }

    /// <summary>Gives (or takes away) minutes for today only.</summary>
    /// <param name="userId">User.</param>
    /// <param name="minutes">Minutes, -240 to 240.</param>
    /// <returns>No content.</returns>
    [HttpPost("Bonus")]
    [ProducesResponseType(StatusCodes.Status204NoContent)]
    [ProducesResponseType(StatusCodes.Status400BadRequest)]
    public ActionResult Bonus([FromQuery] Guid userId, [FromQuery] int minutes)
    {
        if (userId == Guid.Empty || minutes == 0 || Math.Abs(minutes) > 240)
        {
            return BadRequest();
        }

        _service.AddBonus(userId, minutes);
        return NoContent();
    }

    /// <summary>Starts today again for a user: counted time and bonus back to zero.</summary>
    /// <param name="userId">User.</param>
    /// <returns>No content.</returns>
    [HttpPost("Reset")]
    [ProducesResponseType(StatusCodes.Status204NoContent)]
    [ProducesResponseType(StatusCodes.Status400BadRequest)]
    public ActionResult Reset([FromQuery] Guid userId)
    {
        if (userId == Guid.Empty)
        {
            return BadRequest();
        }

        _service.ResetToday(userId);
        return NoContent();
    }
}

/// <summary>One user's standing, for the dashboard.</summary>
public class UserStatus
{
    /// <summary>Gets or sets the user id.</summary>
    public Guid UserId { get; set; }

    /// <summary>Gets or sets the user name.</summary>
    public string Name { get; set; } = string.Empty;

    /// <summary>Gets or sets a value indicating whether the rule is on.</summary>
    public bool Enabled { get; set; }

    /// <summary>Gets or sets today's minutes (-1 = no limit).</summary>
    public int AllowedMinutes { get; set; }

    /// <summary>Gets or sets today's bonus.</summary>
    public int BonusMinutes { get; set; }

    /// <summary>Gets or sets seconds used today.</summary>
    public double UsedSeconds { get; set; }

    /// <summary>Gets or sets seconds left, or null with no limit.</summary>
    public double? SecondsLeft { get; set; }

    /// <summary>Gets or sets a value indicating whether it is bedtime.</summary>
    public bool Bedtime { get; set; }

    /// <summary>Gets or sets when bedtime ends.</summary>
    public string? BedtimeEnds { get; set; }

    /// <summary>Gets or sets when tomorrow's allowance starts.</summary>
    public string NextDayStarts { get; set; } = string.Empty;

    /// <summary>Gets or sets the allowance day.</summary>
    public string Day { get; set; } = string.Empty;

    /// <summary>Gets or sets what is playing now.</summary>
    public List<NowPlaying> NowPlaying { get; set; } = new();

    /// <summary>Gets or sets recent days.</summary>
    public List<DayTotal> History { get; set; } = new();
}

/// <summary>Something playing now.</summary>
public class NowPlaying
{
    /// <summary>Gets or sets the device name.</summary>
    public string Device { get; set; } = string.Empty;

    /// <summary>Gets or sets the app name.</summary>
    public string Client { get; set; } = string.Empty;

    /// <summary>Gets or sets the title.</summary>
    public string Title { get; set; } = string.Empty;

    /// <summary>Gets or sets a value indicating whether it is paused.</summary>
    public bool Paused { get; set; }
}

/// <summary>A day's total.</summary>
public class DayTotal
{
    /// <summary>Gets or sets the day.</summary>
    public string Day { get; set; } = string.Empty;

    /// <summary>Gets or sets minutes watched.</summary>
    public double Minutes { get; set; }
}
