"use client";
import { useEffect, useState } from "react";
import { SubmitHandler, useForm } from "react-hook-form";
import Link from "next/link";
import {
  MessageCircle,
  Phone,
  RotateCcw,
  AlertTriangle,
  CheckCircle2,
  MapPin,
} from "lucide-react";
import toast from "react-hot-toast";
import CopyImageButton from "@/components/misc/CopyImageButton";
import { apiUrl, resolveImageUrl } from "@/lib/backend";

type FormProps = {
  image: FileList;
};

type VideoStatus = {
  path: string;
  status: string;
  frames_processed?: number;
  accident_detected?: boolean;
  max_confidence?: number;
  accident_id?: string;
  image_url?: string;
  address?: string;
  latitude?: number;
  longitude?: number;
  rescue_number?: string;
  whatsapp_status?: string;
  whatsapp_provider?: string;
  whatsapp_link?: string;
};

const DEFAULT_WHATSAPP =
  process.env.NEXT_PUBLIC_WHATSAPP_TO || "+923198334084";

const InputForm = () => {
  const [video, setVideo] = useState<string | null>(null);
  const [videoPath, setVideoPath] = useState<string | null>(null);
  const [videoStatus, setVideoStatus] = useState<VideoStatus | null>(null);
  const [uploading, setUploading] = useState(false);
  const [coords, setCoords] = useState<{ lat: number; lng: number } | null>(
    null
  );
  const [locationLabel, setLocationLabel] = useState("");
  const [locating, setLocating] = useState(false);

  const { register, handleSubmit, watch, reset } = useForm<FormProps>();
  const selectedFiles = watch("image");
  const selectedFileName = selectedFiles?.[0]?.name;

  const handleUseCurrentLocation = () => {
    if (typeof navigator === "undefined" || !navigator.geolocation) {
      toast.error("Browser geolocation is not supported.");
      return;
    }
    setLocating(true);
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        const lat = Number(pos.coords.latitude.toFixed(6));
        const lng = Number(pos.coords.longitude.toFixed(6));
        setCoords({ lat, lng });
        if (!locationLabel.trim()) {
          setLocationLabel(`GPS ${lat}, ${lng}`);
        }
        toast.success(`Location set: ${lat}, ${lng}`);
        setLocating(false);
      },
      () => {
        toast.error("Location permission denied — you can type address manually.");
        setLocating(false);
      },
      { timeout: 6000 }
    );
  };

  const startStream = (path: string) => {
    setVideoStatus({ path, status: "processing", accident_detected: false });
    setVideoPath(path);
    const params = new URLSearchParams({ t: String(Date.now()) });
    if (coords) {
      params.set("lat", String(coords.lat));
      params.set("lng", String(coords.lng));
    }
    if (locationLabel.trim()) {
      params.set("address", locationLabel.trim());
      params.set("city", locationLabel.trim());
    }
    setVideo(
      apiUrl(
        `/api/v1/public/show-video/static/videos/${encodeURIComponent(
          path
        )}?${params.toString()}`
      )
    );
  };

  const onSubmit: SubmitHandler<FormProps> = async (data) => {
    if (!data.image?.[0]) {
      toast.error("Please select a video file first.");
      return;
    }
    setUploading(true);
    try {
      const formData = new FormData();
      formData.append("image", data.image[0]);

      const response = await fetch(apiUrl("/api/v1/public/upload-video"), {
        method: "POST",
        body: formData,
      });
      const results = await response.json();
      if (results.status === "success" && results.path) {
        startStream(results.path);
      } else {
        toast.error("Video upload failed.");
      }
    } catch (err) {
      toast.error("Could not connect to backend server.");
    } finally {
      setUploading(false);
    }
  };

  useEffect(() => {
    if (!videoPath || videoStatus?.status === "completed") return;
    let active = true;

    const poll = async () => {
      try {
        const res = await fetch(
          apiUrl(
            `/api/v1/public/video-status/${encodeURIComponent(videoPath)}`
          )
        );
        if (!res.ok) return;
        const data: VideoStatus = await res.json();
        if (active) {
          setVideoStatus(data);
        }
      } catch (err) {}
    };

    poll();
    const timer = setInterval(poll, 1000);

    return () => {
      active = false;
      clearInterval(timer);
    };
  }, [videoPath, videoStatus?.status]);

  const handleReset = () => {
    setVideo(null);
    setVideoPath(null);
    setVideoStatus(null);
    reset();
  };

  const fallbackDigits = DEFAULT_WHATSAPP.replace(/\D/g, "");
  const effectiveLat = videoStatus?.latitude ?? coords?.lat ?? 28.2367583;
  const effectiveLng = videoStatus?.longitude ?? coords?.lng ?? 83.9960459;
  const effectiveAddress =
    videoStatus?.address ||
    locationLabel.trim() ||
    "Mahendrapul, Pokhara 33700, Nepal";
  const mapsUrl = `https://www.google.com/maps/search/?api=1&query=${effectiveLat},${effectiveLng}`;

  const manualWaUrl = `https://wa.me/${fallbackDigits}?text=${encodeURIComponent(
    `🚨 *Accident Alert*\n📍 Location: ${effectiveAddress}\n🗺️ Google Map: ${mapsUrl}\n🚑 Rescue Helpline: 1122 | Police: 15 | Fire: 16`
  )}`;

  return (
    <main className="max-w-[900px] min-h-[400px] mx-auto space-y-4">
      {video ? (
        <div className="space-y-4">
          <div className="w-full min-h-[200px] md:min-h-[400px] border-4 rounded-md border-dashed p-1 bg-black">
            <img
              src={video}
              alt="Live Accident Detection Stream"
              className="w-full h-full object-contain rounded-md"
            />
          </div>

          {videoStatus?.accident_detected ? (
            <div className="p-4 rounded-md border-2 border-red-500 bg-red-50 space-y-4">
              <div className="flex items-center gap-2 text-red-700 font-bold text-lg">
                <AlertTriangle className="w-5 h-5" />
                <span>
                  Accident Detected (
                  {Math.round((videoStatus.max_confidence || 0) * 100)}%
                  confidence)
                </span>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4 items-start">
                {videoStatus.image_url && (
                  <div className="space-y-2">
                    <p className="text-xs font-semibold uppercase text-gray-600">
                      Captured Accident Picture
                    </p>
                    <img
                      src={resolveImageUrl(videoStatus.image_url)}
                      alt="Captured Accident Frame"
                      className="w-full max-h-56 object-cover rounded-md border"
                    />
                  </div>
                )}

                <div className="space-y-2 text-sm text-gray-800">
                  <p className="text-xs font-semibold uppercase text-gray-600">
                    Accident Location &amp; Alert Status
                  </p>
                  <p>
                    <strong>Location:</strong> {effectiveAddress}
                  </p>
                  <p>
                    <strong>Coordinates:</strong> {effectiveLat}, {effectiveLng}{" "}
                    (
                    <a
                      href={mapsUrl}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-blue-600 underline"
                    >
                      Google Maps
                    </a>
                    )
                  </p>
                  <p className="text-gray-700">
                    {videoStatus.whatsapp_status === "sent"
                      ? `WhatsApp alert automatically sent via ${videoStatus.whatsapp_provider} to ${DEFAULT_WHATSAPP}.`
                      : `No automatic WhatsApp gateway key is set in server/.env yet. Click "Copy Photo" then "Send WhatsApp" (and paste Ctrl+V) to send both picture & location to ${DEFAULT_WHATSAPP}:`}
                  </p>
                </div>
              </div>

              <div className="flex flex-wrap gap-2 items-center">
                <a
                  href={`tel:${videoStatus.rescue_number || "1122"}`}
                  className="inline-flex items-center gap-2 px-4 py-2 rounded-md bg-red-600 text-white font-semibold text-sm hover:bg-red-700"
                >
                  <Phone className="w-4 h-4" />
                  Call {videoStatus.rescue_number || "1122"}
                </a>
                {videoStatus.whatsapp_link && (
                  <a
                    href={videoStatus.whatsapp_link}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center gap-2 px-4 py-2 rounded-md bg-green-600 text-white font-semibold text-sm hover:bg-green-700"
                  >
                    <MessageCircle className="w-4 h-4" />
                    Send WhatsApp ({DEFAULT_WHATSAPP})
                  </a>
                )}
                <CopyImageButton imageUrl={resolveImageUrl(videoStatus.image_url)} />
                {videoStatus.accident_id && (
                  <Link
                    href={`/dashboard/accident/${videoStatus.accident_id}`}
                    className="inline-flex items-center px-4 py-2 rounded-md bg-gray-900 text-white font-semibold text-sm hover:bg-gray-800"
                  >
                    View in Dashboard
                  </Link>
                )}
              </div>
            </div>
          ) : videoStatus?.status === "completed" ? (
            <div className="p-4 rounded-md border border-slate-300 bg-slate-50 space-y-3">
              <div className="flex items-center gap-2 text-slate-800 font-semibold">
                <CheckCircle2 className="w-5 h-5 text-slate-600" />
                <span>
                  Scan completed ({videoStatus.frames_processed || 0} frames) —
                  no accident detected above 40% threshold (max confidence:{" "}
                  {Math.round((videoStatus.max_confidence || 0) * 100)}%).
                </span>
              </div>
              <div className="flex flex-wrap gap-3">
                <a
                  href="tel:1122"
                  className="inline-flex items-center gap-2 px-3 py-2 rounded-md bg-red-600 text-white text-sm font-semibold"
                >
                  <Phone className="w-4 h-4" />
                  Call 1122
                </a>
                <a
                  href={manualWaUrl}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-2 px-3 py-2 rounded-md bg-green-600 text-white text-sm font-semibold"
                >
                  <MessageCircle className="w-4 h-4" />
                  Manual WhatsApp ({DEFAULT_WHATSAPP})
                </a>
              </div>
            </div>
          ) : (
            <div className="p-3 rounded-md border bg-slate-50 text-sm text-slate-700">
              Scanning video with accident model (`i1-yolov8s.pt`) — frames
              processed: {videoStatus?.frames_processed || 0}...
            </div>
          )}

          <button
            type="button"
            onClick={handleReset}
            className="inline-flex items-center gap-2 px-5 py-3 rounded-md border border-gray-300 bg-white font-semibold text-sm hover:bg-gray-50"
          >
            <RotateCcw className="w-4 h-4" />
            Test Another Video
          </button>
        </div>
      ) : (
        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          <div className="flex flex-col sm:flex-row gap-2">
            <input
              type="text"
              value={locationLabel}
              onChange={(e) => setLocationLabel(e.target.value)}
              placeholder="Camera / Accident Location (optional, e.g. Canal Road, Lahore)"
              className="flex-1 px-3 py-2 rounded-md border bg-white text-sm outline-none"
            />
            <button
              type="button"
              onClick={handleUseCurrentLocation}
              disabled={locating}
              className="inline-flex items-center justify-center gap-2 px-4 py-2 rounded-md border border-gray-300 bg-white hover:bg-gray-50 text-sm font-semibold"
            >
              <MapPin className="w-4 h-4 text-red-600" />
              {locating
                ? "Getting GPS..."
                : coords
                ? `GPS: ${coords.lat}, ${coords.lng}`
                : "Use Current GPS"}
            </button>
          </div>

          <div>
            <label
              htmlFor="image"
              className="uppercase min-h-[200px] md:min-h-[340px] py-10 px-4 text-center border-4 rounded-lg border-dashed bg-slate-100 flex flex-col items-center justify-center cursor-pointer"
            >
              <span className="font-semibold text-gray-800">
                {selectedFileName
                  ? `Selected: ${selectedFileName}`
                  : "Click to upload accident video"}
              </span>
              <span className="text-xs text-gray-500 mt-2 normal-case">
                Runs YOLOv8 accident detection (`i1-yolov8s.pt`) &amp; prepares
                accident picture + location for Rescue 1122 / WhatsApp
              </span>
            </label>
            <input
              type="file"
              accept="video/*"
              {...register("image")}
              id="image"
              className="hidden"
            />
          </div>
          <div className="flex flex-col sm:flex-row gap-3">
            <button
              type="submit"
              disabled={uploading}
              className="font-bold py-4 px-8 bg-gray-900 rounded-md text-white flex-1 disabled:opacity-60"
            >
              {uploading ? "Uploading..." : "Submit this Video"}
            </button>
            <button
              type="button"
              onClick={() => startStream("car-crash.mov")}
              className="font-bold py-4 px-6 bg-orange-600 hover:bg-orange-700 rounded-md text-white"
            >
              Test Sample Crash Video
            </button>
          </div>
        </form>
      )}
    </main>
  );
};

export default InputForm;
