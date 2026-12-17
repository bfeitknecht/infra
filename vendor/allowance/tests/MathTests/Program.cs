// Checks the day, bedtime and warning arithmetic. Run: dotnet run
using System;
using System.Collections.Generic;
using Jellyfin.Plugin.Allowance;
using Jellyfin.Plugin.Allowance.Configuration;

var fails = 0;
var count = 0;
void Check(string name, bool ok)
{
    count++;
    if (!ok) { fails++; Console.WriteLine("FAIL " + name); }
}

DateTime T(int d, int h, int m = 0) => new DateTime(2026, 12, d, h, m, 0); // 6 Dec 2026 is a Sunday

// Allowance day boundaries.
Check("1 AM belongs to the evening before (start 4)", AllowanceMath.AllowanceDay(T(9, 1), 4) == new DateTime(2026, 12, 8));
Check("4 AM starts the new day", AllowanceMath.AllowanceDay(T(9, 4), 4) == new DateTime(2026, 12, 9));
Check("start 0 is midnight", AllowanceMath.AllowanceDay(T(9, 0, 1), 0) == new DateTime(2026, 12, 9));
Check("start hour clamped", AllowanceMath.AllowanceDay(T(9, 12), 99) == new DateTime(2026, 12, 8));

// Normalising damaged rules.
var r = new UserRule { MinutesByDay = new List<int> { 1, 2 }, WarnAtMinutes = new List<int> { 2, 10, 10, -3, 999 }, GraceCapMinutes = 0 };
AllowanceMath.Normalize(r);
Check("short day list replaced by defaults", r.MinutesByDay.Count == 7 && r.MinutesByDay[0] == 120);
Check("warnings cleaned and sorted", string.Join(",", r.WarnAtMinutes) == "10,2");
Check("grace cap at least 1", r.GraceCapMinutes == 1);
var r2 = new UserRule { MinutesByDay = new List<int> { -5, 0, 30, 5000, 60, 60, 60 } };
AllowanceMath.Normalize(r2);
Check("negatives mean no limit, big values capped", r2.MinutesByDay[0] == -1 && r2.MinutesByDay[1] == 0 && r2.MinutesByDay[3] == 1440);
Check("weekday lookup (Wednesday 9 Dec)", AllowanceMath.MinutesFor(r2, new DateTime(2026, 12, 9)) == 1440);

// Bedtime: Sun-Thu 8:30 PM, Fri-Sat 9:30 PM, wake 7:00.
var b = new UserRule { BedtimeEnabled = true, WakeMinutes = 420, BedtimeByDay = new List<int> { 1230, 1230, 1230, 1230, 1230, 1290, 1290 } };
AllowanceMath.Normalize(b);
Check("Wed 8:29 PM is not bedtime", !AllowanceMath.InBedtime(b, T(9, 20, 29)));
Check("Wed 8:30 PM is bedtime", AllowanceMath.InBedtime(b, T(9, 20, 30)));
Check("Thu 3 AM is still bedtime", AllowanceMath.InBedtime(b, T(10, 3)));
Check("Thu 7:00 AM is awake", !AllowanceMath.InBedtime(b, T(10, 7)));
Check("Fri 9 PM is not bedtime (Friday is later)", !AllowanceMath.InBedtime(b, T(11, 21)));
Check("Fri 9:30 PM is bedtime", AllowanceMath.InBedtime(b, T(11, 21, 30)));
Check("bedtime ends tomorrow 7 AM when it's evening", AllowanceMath.BedtimeEnds(b, T(9, 22)) == T(10, 7));
Check("bedtime ends today 7 AM when it's early morning", AllowanceMath.BedtimeEnds(b, T(10, 2)) == T(10, 7));
b.BedtimeByDay[3] = -1; // no bedtime on Wednesday night
Check("no bedtime on Wednesday night", !AllowanceMath.InBedtime(b, T(9, 23)));
Check("so Thursday early morning is free too", !AllowanceMath.InBedtime(b, T(10, 3)));
Check("but Wednesday early morning (Tuesday night) is bedtime", AllowanceMath.InBedtime(b, T(9, 3)));
b.BedtimeEnabled = false;
Check("bedtime off", !AllowanceMath.InBedtime(b, T(9, 23)));

// Warnings: each mark once; a jump past two marks warns once.
var warned = new List<int>();
var marks = new List<int> { 10, 2 };
Check("no warning at 11 min", !AllowanceMath.ShouldWarn(marks, warned, 11 * 60));
Check("warning at 10 min", AllowanceMath.ShouldWarn(marks, warned, 10 * 60));
Check("not again at 9 min", !AllowanceMath.ShouldWarn(marks, warned, 9 * 60));
Check("warning at 2 min", AllowanceMath.ShouldWarn(marks, warned, 119));
Check("none once time is up", !AllowanceMath.ShouldWarn(marks, new List<int>(), 0));
var w2 = new List<int>();
Check("jump past both warns once", AllowanceMath.ShouldWarn(marks, w2, 60) && w2.Count == 2 && !AllowanceMath.ShouldWarn(marks, w2, 30));

// Words.
Check("say 1 minute", AllowanceMath.Say(30) == "about a minute");
Check("say 9 minutes", AllowanceMath.Say(500) == "9 minutes");
Check("say 1 hour", AllowanceMath.Say(3600) == "1 hour");
Check("say 1 hour 1 minute", AllowanceMath.Say(3660) == "1 hour 1 minute");
Check("say 2 hours 30 minutes", AllowanceMath.Say(9000) == "2 hours 30 minutes");
Check("clock", AllowanceMath.Clock(T(9, 19, 5)) == "7:05 PM");

// Daylight saving: a day key is a calendar date, so a 23- or 25-hour day is still one day.
var spring = new DateTime(2027, 3, 14, 3, 30, 0);
Check("DST morning before 4 AM belongs to the day before", AllowanceMath.Key(AllowanceMath.AllowanceDay(spring, 4)) == "2027-03-13");

Console.WriteLine($"{count - fails}/{count} passed");
return fails == 0 ? 0 : 1;
