"use client";
import { useState } from "react";
import { Copy, Download } from "lucide-react";
import toast from "react-hot-toast";

type CopyImageButtonProps = {
  imageUrl?: string;
};

export default function CopyImageButton({ imageUrl }: CopyImageButtonProps) {
  const [copying, setCopying] = useState(false);

  if (!imageUrl) return null;

  const handleCopyImage = async () => {
    setCopying(true);
    try {
      const response = await fetch(imageUrl, { mode: "cors" });
      const blob = await response.blob();
      const bitmap = await createImageBitmap(blob);
      const canvas = document.createElement("canvas");
      canvas.width = bitmap.width;
      canvas.height = bitmap.height;
      const ctx = canvas.getContext("2d");
      if (!ctx) throw new Error("Canvas unavailable");
      ctx.drawImage(bitmap, 0, 0);

      const pngBlob = await new Promise<Blob>((resolve, reject) => {
        canvas.toBlob((b) => {
          if (b) resolve(b);
          else reject(new Error("PNG conversion failed"));
        }, "image/png");
      });

      await navigator.clipboard.write([
        new ClipboardItem({ "image/png": pngBlob }),
      ]);
      toast.success("Accident photo copied! Paste (Ctrl+V) in WhatsApp.");
    } catch (err) {
      toast.error("Could not copy image directly — use Download Photo.");
    } finally {
      setCopying(false);
    }
  };

  return (
    <div className="inline-flex flex-wrap gap-2">
      <button
        type="button"
        onClick={handleCopyImage}
        disabled={copying}
        className="inline-flex items-center gap-2 px-3 py-2 rounded-md bg-blue-600 text-white font-semibold text-sm hover:bg-blue-700 disabled:opacity-60"
      >
        <Copy className="w-4 h-4" />
        {copying ? "Copying..." : "Copy Photo for WhatsApp"}
      </button>
      <a
        href={imageUrl}
        download="accident-frame.jpg"
        target="_blank"
        rel="noopener noreferrer"
        className="inline-flex items-center gap-2 px-3 py-2 rounded-md border border-gray-300 bg-white text-gray-800 font-semibold text-sm hover:bg-gray-50"
      >
        <Download className="w-4 h-4" />
        Download Photo
      </a>
    </div>
  );
}
