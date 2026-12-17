using MediaBrowser.Controller;
using MediaBrowser.Controller.Plugins;
using Microsoft.Extensions.DependencyInjection;

namespace Jellyfin.Plugin.Allowance;

/// <summary>
/// Registers the allowance services with the server.
/// </summary>
public class ServiceRegistrator : IPluginServiceRegistrator
{
    /// <inheritdoc />
    public void RegisterServices(IServiceCollection serviceCollection, IServerApplicationHost applicationHost)
    {
        serviceCollection.AddSingleton<UsageStore>();
        serviceCollection.AddSingleton<AllowanceService>();
        serviceCollection.AddHostedService(sp => sp.GetRequiredService<AllowanceService>());
    }
}
