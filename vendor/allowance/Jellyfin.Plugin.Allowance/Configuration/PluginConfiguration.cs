using System;
using System.Collections.Generic;
using MediaBrowser.Model.Plugins;

namespace Jellyfin.Plugin.Allowance.Configuration;

/// <summary>
/// What happens when time runs out in the middle of something.
/// </summary>
public enum GraceMode
{
    /// <summary>Stop straight away.</summary>
    None = 0,

    /// <summary>Let the current episode or film finish, up to a cap.</summary>
    FinishCurrent = 1
}

/// <summary>
/// The plugin's settings.
/// </summary>
public class PluginConfiguration : BasePluginConfiguration
{
    /// <summary>Gets or sets the hour (0-23, server time) at which a new day's allowance starts.</summary>
    public int DayStartsAtHour { get; set; } = 4;

    /// <summary>Gets or sets the rules, one per user that has an allowance.</summary>
    public List<UserRule> Rules { get; set; } = new();
}

/// <summary>
/// One user's allowance.
/// </summary>
public class UserRule
{
    /// <summary>Gets or sets the Jellyfin user id.</summary>
    public Guid UserId { get; set; }

    /// <summary>Gets or sets a value indicating whether the allowance is switched on.</summary>
    public bool Enabled { get; set; } = true;

    /// <summary>Gets or sets the minutes allowed on each day, Sunday first. -1 means no limit that day.</summary>
    public List<int> MinutesByDay { get; set; } = new();

    /// <summary>Gets or sets a value indicating whether bedtime applies.</summary>
    public bool BedtimeEnabled { get; set; }

    /// <summary>Gets or sets bedtime, in minutes after midnight, Sunday first (the night that starts on that day).</summary>
    public List<int> BedtimeByDay { get; set; } = new();

    /// <summary>Gets or sets the morning time when bedtime ends, in minutes after midnight.</summary>
    public int WakeMinutes { get; set; } = 7 * 60;

    /// <summary>Gets or sets the minutes-left marks at which a warning is shown, largest first.</summary>
    public List<int> WarnAtMinutes { get; set; } = new();

    /// <summary>Gets or sets the grace mode.</summary>
    public GraceMode Grace { get; set; } = GraceMode.FinishCurrent;

    /// <summary>Gets or sets the most extra minutes the grace may give.</summary>
    public int GraceCapMinutes { get; set; } = 30;

    /// <summary>Gets or sets a value indicating whether music counts.</summary>
    public bool CountMusic { get; set; }

    /// <summary>Gets or sets libraries whose items never count (for example a documentaries library).</summary>
    public List<Guid> FreeLibraryIds { get; set; } = new();

    /// <summary>Gets or sets a value indicating whether to show the time left when playback starts.</summary>
    public bool ShowLeftOnStart { get; set; } = true;

    /// <summary>Gets or sets a value indicating whether to sign a device out if it keeps playing after being told to stop.</summary>
    public bool SignOutIfIgnored { get; set; }
}
