# Allowance, a Jellyfin plugin

A daily screen-time allowance for each user on a Jellyfin server (12.4 or later). It counts only
time spent playing, warns on screen at the marks you choose, lets the item that was on when time ran
out finish (up to a cap), then stops playback with Jellyfin's own remote-control commands.

- `Jellyfin.Plugin.Allowance/`: the plugin. `AllowanceService.cs` does the counting and stopping
  every 5 seconds; `AllowanceMath.cs` has the day, bedtime and warning arithmetic;
  `Api/AllowanceController.cs` is the admin-only API behind the dashboard page
  (`Configuration/configPage.html`).
- `tests/MathTests/`: `dotnet run` checks the arithmetic (34 checks).
- `tests/integration.py`: plays the part of a Jellyfin app against a fresh, throwaway server with
  the plugin installed (22 checks). See the top of the file for how to run it.

Build: `dotnet build -c Release` in `Jellyfin.Plugin.Allowance/` with the .NET 10 SDK. Install by
copying `Jellyfin.Plugin.Allowance.dll` into `plugins/Allowance_1.0.0.0/` in Jellyfin's data folder
and restarting.

Data: rules are in the plugin's settings XML; counted time is in
`plugins/configurations/Allowance/usage.json` (60 days kept). The plugin makes no network requests.

MIT licence (see LICENSE).
