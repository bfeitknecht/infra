import { expect, test } from "bun:test";
import { runInNewContext } from "node:vm";

const script = await Bun.file(
  new URL(
    "../kubernetes/applications/media/jellyfin-branding/seasons.js",
    import.meta.url,
  ),
).text();

// Seerr uses the same numbers for different request and library states.
const REQUEST = {
  PENDING: 1,
  APPROVED: 2,
  DECLINED: 3,
  FAILED: 4,
  COMPLETED: 5,
};
const MEDIA = {
  UNKNOWN: 1,
  PENDING: 2,
  PROCESSING: 3,
  AVAILABLE: 5,
  DELETED: 7,
};

async function details(info, bundled) {
  const api = { fetchTvShowDetails: async () => ({ mediaInfo: info }) };
  const je = { seerrStatus: { REQUEST, MEDIA } };
  if (bundled) je.jellyseerrAPI = api;
  const document = new EventTarget();
  runInNewContext(script, { document, window: { JellyfinEnhanced: je } });
  document.src = "/JellyfinEnhanced/script?v=12.16";
  document.dispatchEvent(new Event("load"));
  if (!bundled) je.jellyseerrAPI = api;
  return (await api.fetchTvShowDetails()).mediaInfo;
}

for (const bundled of [true, false]) {
  test(`The Office: all nine missing seasons can be requested (bundled: ${bundled})`, async () => {
    const seasons = Array.from({ length: 9 }, (_, i) => ({
      seasonNumber: i + 1,
      status: MEDIA.UNKNOWN,
    }));
    const info = {
      seasons,
      requests: [
        {
          status: REQUEST.DECLINED,
          seasons: seasons.map((s) => ({ ...s, status: REQUEST.DECLINED })),
        },
      ],
    };
    const result = await details(info, bundled);
    expect(result.requests).toHaveLength(0);
    expect(result.seasons).toEqual(seasons);
    expect(info.requests).toHaveLength(1);
  });
}

test("completed history cannot mask a pending HD request or an approved 4K request", async () => {
  const seasons = [
    { seasonNumber: 1, status: MEDIA.DELETED, status4k: MEDIA.AVAILABLE },
  ];
  const info = {
    seasons,
    requests: [
      { status: REQUEST.PENDING, is4k: false, seasons },
      { status: REQUEST.APPROVED, is4k: true, seasons },
      { status: REQUEST.COMPLETED, is4k: false, seasons },
    ],
  };
  const result = await details(info, true);
  expect(result.requests.map((r) => [r.is4k, r.seasons[0].status])).toEqual([
    [false, MEDIA.PENDING],
    [true, MEDIA.PROCESSING],
  ]);
  expect(result.seasons[0].status4k).toBe(MEDIA.AVAILABLE);
  expect(result.seasons[0].status).toBe(MEDIA.DELETED);
});
