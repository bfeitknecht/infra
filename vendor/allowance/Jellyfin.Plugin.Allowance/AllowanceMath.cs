using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using Jellyfin.Plugin.Allowance.Configuration;

namespace Jellyfin.Plugin.Allowance;

/// <summary>
/// The date and limit arithmetic, kept free of server types so it is easy to test.
/// </summary>
public static class AllowanceMath
{
    /// <summary>Default minutes per day, Sunday first.</summary>
    public static readonly int[] DefaultMinutes = { 120, 60, 60, 60, 60, 60, 120 };

    /// <summary>Default warning marks.</summary>
    public static readonly int[] DefaultWarnings = { 10, 2 };

    /// <summary>Default bedtime (8:30 PM on school nights, 9:30 PM on Friday and Saturday).</summary>
    public static readonly int[] DefaultBedtimes = { 1230, 1230, 1230, 1230, 1230, 1290, 1290 };

    /// <summary>Gets the allowance day a local time belongs to (the day starts at <paramref name="startHour"/>).</summary>
    /// <param name="localNow">Server local time.</param>
    /// <param name="startHour">Hour the day starts.</param>
    /// <returns>The day's date.</returns>
    public static DateTime AllowanceDay(DateTime localNow, int startHour)
    {
        startHour = Math.Clamp(startHour, 0, 23);
        return localNow.AddHours(-startHour).Date;
    }

    /// <summary>Formats a day as its storage key.</summary>
    /// <param name="day">The day.</param>
    /// <returns>yyyy-MM-dd.</returns>
    public static string Key(DateTime day) => day.ToString("yyyy-MM-dd", CultureInfo.InvariantCulture);

    /// <summary>Puts a rule's lists into a known shape (7 days, sorted warnings, sane caps).</summary>
    /// <param name="rule">The rule, changed in place.</param>
    public static void Normalize(UserRule rule)
    {
        rule.MinutesByDay = Fix(rule.MinutesByDay, DefaultMinutes, -1, 24 * 60);
        rule.BedtimeByDay = Fix(rule.BedtimeByDay, DefaultBedtimes, -1, (24 * 60) - 1);
        rule.WarnAtMinutes = (rule.WarnAtMinutes ?? new List<int>())
            .Where(m => m > 0 && m <= 240).Distinct().OrderByDescending(m => m).Take(5).ToList();
        rule.WakeMinutes = Math.Clamp(rule.WakeMinutes, 0, 12 * 60);
        rule.GraceCapMinutes = Math.Clamp(rule.GraceCapMinutes, 1, 240);
        rule.FreeLibraryIds ??= new List<Guid>();
    }

    /// <summary>Gets the minutes allowed on an allowance day, or -1 for no limit.</summary>
    /// <param name="rule">The rule.</param>
    /// <param name="day">The allowance day.</param>
    /// <returns>Minutes.</returns>
    public static int MinutesFor(UserRule rule, DateTime day) => rule.MinutesByDay[(int)day.DayOfWeek];

    /// <summary>
    /// Works out whether a local time is inside the rule's bedtime. The night that starts on a given
    /// calendar day uses that day's bedtime, and runs until the wake time the next morning.
    /// </summary>
    /// <param name="rule">The rule.</param>
    /// <param name="localNow">Server local time.</param>
    /// <returns>True during bedtime.</returns>
    public static bool InBedtime(UserRule rule, DateTime localNow)
    {
        if (!rule.BedtimeEnabled)
        {
            return false;
        }

        var minute = (localNow.Hour * 60) + localNow.Minute;
        var tonight = rule.BedtimeByDay[(int)localNow.DayOfWeek];
        if (tonight >= 0 && tonight >= rule.WakeMinutes && minute >= tonight)
        {
            return true;
        }

        if (minute < rule.WakeMinutes)
        {
            var lastNight = rule.BedtimeByDay[(int)localNow.AddDays(-1).DayOfWeek];
            return lastNight >= 0;
        }

        return false;
    }

    /// <summary>Gets when the current bedtime ends.</summary>
    /// <param name="rule">The rule.</param>
    /// <param name="localNow">Server local time, inside bedtime.</param>
    /// <returns>The wake-up time.</returns>
    public static DateTime BedtimeEnds(UserRule rule, DateTime localNow)
    {
        var wakeToday = localNow.Date.AddMinutes(rule.WakeMinutes);
        return localNow < wakeToday ? wakeToday : wakeToday.AddDays(1);
    }

    /// <summary>Picks the warning to show, if a mark has just been passed.</summary>
    /// <param name="marks">Warning marks in minutes, largest first.</param>
    /// <param name="alreadyWarned">Marks already shown today; the passed marks are added to it.</param>
    /// <param name="secondsLeft">Seconds left.</param>
    /// <returns>True if a warning should be shown now.</returns>
    public static bool ShouldWarn(IReadOnlyList<int> marks, List<int> alreadyWarned, double secondsLeft)
    {
        if (secondsLeft <= 0)
        {
            return false;
        }

        var passed = marks.Where(m => secondsLeft <= m * 60 && !alreadyWarned.Contains(m)).ToList();
        if (passed.Count == 0)
        {
            return false;
        }

        alreadyWarned.AddRange(passed);
        return true;
    }

    /// <summary>Says a number of seconds the way a person would.</summary>
    /// <param name="seconds">Seconds.</param>
    /// <returns>Like "1 hour 5 minutes" or "about a minute".</returns>
    public static string Say(double seconds)
    {
        var minutes = (int)Math.Ceiling(Math.Max(0, seconds) / 60.0);
        if (minutes <= 1)
        {
            return "about a minute";
        }

        if (minutes < 60)
        {
            return minutes.ToString(CultureInfo.InvariantCulture) + " minutes";
        }

        var h = minutes / 60;
        var m = minutes % 60;
        var hours = h == 1 ? "1 hour" : h.ToString(CultureInfo.InvariantCulture) + " hours";
        return m == 0 ? hours : hours + " " + m.ToString(CultureInfo.InvariantCulture) + (m == 1 ? " minute" : " minutes");
    }

    /// <summary>Says a clock time.</summary>
    /// <param name="t">Time.</param>
    /// <returns>Like "7:00 AM".</returns>
    public static string Clock(DateTime t) => t.ToString("h:mm tt", CultureInfo.InvariantCulture);

    private static List<int> Fix(List<int>? list, int[] defaults, int min, int max)
    {
        var result = new List<int>(7);
        for (var i = 0; i < 7; i++)
        {
            var v = list != null && list.Count == 7 ? list[i] : defaults[i];
            result.Add(v < 0 ? -1 : Math.Clamp(v, min, max));
        }

        return result;
    }
}
