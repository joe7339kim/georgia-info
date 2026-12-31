import type { MetadataRoute } from "next";
import { allInfoData as rawData } from "../../data";
import { extractNumericScore, isGdaItem } from "../lib/infoHelpers";

const BASE_URL = ["https://georgia-info", "vercel.app"].join(".");

export default function sitemap(): MetadataRoute.Sitemap {
  const restaurants = (rawData as any[]).filter(
    (r) =>
      r.category === "restaurant" &&
      (extractNumericScore(r) !== null || isGdaItem(r))
  );

  const detailRoutes: MetadataRoute.Sitemap = restaurants.map((item) => ({
    url: `${BASE_URL}/restaurants/${item.id}`,
    lastModified: item.updated_date ? new Date(item.updated_date) : new Date(),
    changeFrequency: "weekly",
    priority: 0.8,
  }));

  return [
    {
      url: BASE_URL,
      lastModified: new Date(),
      changeFrequency: "daily",
      priority: 1.0,
    },
    ...detailRoutes,
  ];
}
