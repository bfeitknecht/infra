// Enhanced 12.16 reads request codes as library codes in the season picker.
// Follow Seerr 3.5.2 MediaRequest: only declined and completed release a season.
(() => {
  function install(api) {
    const fetchDetails = api.fetchTvShowDetails;
    api.fetchTvShowDetails = async (...args) => {
      const show = await fetchDetails(...args);
      const info = show?.mediaInfo;
      if (!info?.requests) return show;
      const { REQUEST, MEDIA } = window.JellyfinEnhanced.seerrStatus;
      const requests = info.requests
        .filter(
          (r) =>
            r.status !== REQUEST.DECLINED && r.status !== REQUEST.COMPLETED,
        )
        .map((r) => ({
          ...r,
          seasons: r.seasons?.map((s) => ({
            ...s,
            status:
              r.status === REQUEST.PENDING ? MEDIA.PENDING : MEDIA.PROCESSING,
          })),
        }));
      return { ...show, mediaInfo: { ...info, requests } };
    };
  }
  // The deferred plugin creates its namespace before it loads the API bundle.
  document.addEventListener(
    "load",
    (event) => {
      if (!event.target.src?.includes("/JellyfinEnhanced/script?")) return;
      const je = window.JellyfinEnhanced;
      if (je.jellyseerrAPI) return install(je.jellyseerrAPI);
      Object.defineProperty(je, "jellyseerrAPI", {
        configurable: true,
        set(api) {
          Object.defineProperty(je, "jellyseerrAPI", {
            value: api,
            writable: true,
            configurable: true,
            enumerable: true,
          });
          install(api);
        },
      });
    },
    true,
  );
})();
