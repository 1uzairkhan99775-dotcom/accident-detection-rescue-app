"use client";
import { useEffect, useMemo, useRef } from "react";
import Link from "next/link";
import CustomChart from "@/components/charts/CustomChart";
import { useQuery } from "@tanstack/react-query";
import { OgAccident } from "@/helpers/makeData";
import { ArrowUpRight, MessageCircle, Phone } from "lucide-react";
import toast from "react-hot-toast";
import { apiUrl, resolveImageUrl } from "@/lib/backend";

const DEFAULT_WHATSAPP =
  process.env.NEXT_PUBLIC_WHATSAPP_TO || "+923198334084";

export default function Page() {
  const { data: accidents } = useQuery({
    queryKey: ["accidents"],
    queryFn: async () => {
      const response = await fetch(apiUrl("/api/v1/accident/all"));
      return await response.json();
    },
    refetchInterval: 3000,
  });

  const sortedAccidents: OgAccident[] = useMemo(() => {
    if (!accidents?.datas) return [];
    return [...accidents.datas].sort(
      (a: OgAccident, b: OgAccident) =>
        new Date(b.date).getTime() - new Date(a.date).getTime()
    );
  }, [accidents]);

  const prevCountRef = useRef<number | null>(null);
  useEffect(() => {
    const count = sortedAccidents.length;
    if (prevCountRef.current !== null && count > prevCountRef.current) {
      const latest = sortedAccidents[0];
      toast.error(
        `New Accident Detected (${latest.severityInPercentage}%) at ${latest.address}`,
        { duration: 6000 }
      );
    }
    if (accidents?.datas) {
      prevCountRef.current = count;
    }
  }, [sortedAccidents, accidents?.datas]);

  const waDigits = DEFAULT_WHATSAPP.replace(/\D/g, "");

  return (
    <div className="space-y-8">
      <div>
        <div className="flex flex-wrap items-center justify-between gap-2 pb-5">
          <h2 className="text-xl sm:text-2xl font-bold underline">
            Accidents Overview (Per month)
          </h2>
          <span className="inline-flex items-center gap-2 text-xs font-semibold bg-green-100 text-green-800 px-3 py-1 rounded-full">
            <span className="w-2 h-2 rounded-full bg-green-600 animate-pulse" />
            Live Auto-Sync (3s)
          </span>
        </div>
        {accidents?.datas && <CustomChart datas={accidents?.datas} />}
      </div>

      <div>
        <div className="flex items-center justify-between pb-4">
          <h3 className="text-lg sm:text-xl font-bold underline">
            Latest Accidents &amp; Rescue Alerts ({sortedAccidents.length})
          </h3>
          <Link
            href="/dashboard/all-datas"
            className="text-sm font-semibold text-orange-600 underline"
          >
            View All Table
          </Link>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
          {sortedAccidents.slice(0, 6).map((item) => {
            const mapsUrl = `https://www.google.com/maps/search/?api=1&query=${item.latitude},${item.longitude}`;
            const origin =
              typeof window !== "undefined"
                ? window.location.origin
                : "http://localhost:3000";
            const imgSrc = resolveImageUrl(item.image_url);
            const fullImgUrl =
              imgSrc.startsWith("/") && typeof window !== "undefined"
                ? `${origin}${imgSrc}`
                : imgSrc;
            const waUrl = `https://wa.me/${waDigits}?text=${encodeURIComponent(
              `🚨 *Accident Alert* - ${item.severity} (${item.severityInPercentage}%)\n📅 Date & Time: ${new Date(item.date).toLocaleString()}\n📍 Location: ${item.address}\n🏙️ City: ${item.city || "N/A"}\n🌐 Coordinates: ${item.latitude}, ${item.longitude}\n🗺️ Google Map: ${mapsUrl}\n🚑 Rescue Helpline: ${item.rescueNumber || "1122"} | Police: 15 | Fire: 16\n📸 Accident Picture: ${fullImgUrl}\n🔗 Dashboard: ${origin}/dashboard/accident/${item.id}`
            )}`;

            return (
              <div
                key={item.id}
                className="bg-white rounded-md shadow-sm border overflow-hidden flex flex-col"
              >
                {imgSrc && (
                  <img
                    src={imgSrc}
                    alt={item.address}
                    className="w-full h-44 object-cover bg-slate-100"
                  />
                )}
                <div className="p-4 space-y-2 flex-1 flex flex-col justify-between">
                  <div className="space-y-1 text-sm">
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-bold text-red-600">
                        {item.severity} ({item.severityInPercentage}%)
                      </span>
                      <span className="text-xs font-semibold bg-red-100 text-red-700 px-2 py-0.5 rounded">
                        Rescue {item.rescueNumber || "1122"}
                      </span>
                    </div>
                    <p className="font-medium text-gray-900 line-clamp-2">
                      {item.address}
                    </p>
                    <p className="text-xs text-gray-500">
                      {new Date(item.date).toLocaleString()}
                    </p>
                  </div>

                  <div className="pt-3 flex flex-wrap gap-2 items-center">
                    <a
                      href={`tel:${item.rescueNumber || "1122"}`}
                      className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded bg-red-600 text-white text-xs font-semibold"
                    >
                      <Phone className="w-3.5 h-3.5" />
                      {item.rescueNumber || "1122"}
                    </a>
                    <a
                      href={waUrl}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded bg-green-600 text-white text-xs font-semibold"
                    >
                      <MessageCircle className="w-3.5 h-3.5" />
                      WhatsApp
                    </a>
                    <Link
                      href={`/dashboard/accident/${item.id}`}
                      className="ml-auto inline-flex items-center gap-1 text-xs font-bold text-orange-600 underline"
                    >
                      Details <ArrowUpRight className="w-3.5 h-3.5" />
                    </Link>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
