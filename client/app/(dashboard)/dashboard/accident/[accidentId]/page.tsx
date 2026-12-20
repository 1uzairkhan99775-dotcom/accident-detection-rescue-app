"use client";

import GridContainer from "@/components/layouts/GridContainer";
import dynamic from "next/dynamic";
const CustomMap = dynamic(() => import("@/components/misc/CustomMap"), {
  ssr: false,
});
import React, { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import Image from "next/image";
import { Button } from "@/components/ui/button";
import { sendQuickMail } from "@/actions/quick-mail";
import { useForm } from "react-hook-form";
import { rescueTeamLists } from "@/datas/rescueTeams";
import toast from "react-hot-toast";
import { MessageCircle, Phone } from "lucide-react";
import CopyImageButton from "@/components/misc/CopyImageButton";
import { apiUrl, resolveImageUrl } from "@/lib/backend";

type Props = {};

export default function SingleAccidentPage({ params }: any) {
  const [checkedItems, setCheckedItems] = useState(rescueTeamLists);
  const [allChecked, setAllChecked] = useState(false);
  const [whatsappPhone, setWhatsappPhone] = useState(
    process.env.NEXT_PUBLIC_WHATSAPP_TO || ""
  );
  const [whatsappLink, setWhatsappLink] = useState("");
  const [sendingWhatsapp, setSendingWhatsapp] = useState(false);

  const {
    handleSubmit,
    formState: { errors },
  } = useForm();
  const {
    data: singleAccident,
    isLoading,
    error,
  } = useQuery({
    queryKey: ["accident", params.accidentId],
    queryFn: async () => {
      const response = await fetch(
        apiUrl(`/api/v1/accident/${params.accidentId}`)
      );
      return await response.json();
    },
  });

  const handleCheckAll = () => {
    const nextState = !allChecked;
    setAllChecked(nextState);
    setCheckedItems((prev) =>
      prev.map((rescueTeam) => ({ ...rescueTeam, isChecked: nextState }))
    );
  };

  const handleCheckboxChangeFinal = (id: string) => {
    setCheckedItems((prev) =>
      prev.map((rescueTeam) =>
        rescueTeam.id === id
          ? { ...rescueTeam, isChecked: !rescueTeam.isChecked }
          : rescueTeam
      )
    );
  };

  useEffect(() => {
    const isEveryChecked = checkedItems.every(
      (rescueTeam) => rescueTeam.isChecked
    );
    setAllChecked(isEveryChecked);
  }, [checkedItems]);

  const rescueNumber =
    singleAccident?.data?.rescueNumber ||
    process.env.NEXT_PUBLIC_RESCUE_NUMBER ||
    "1122";

  const onSubmit = async () => {
    const { latitude, longitude, address } = singleAccident?.data;
    const response = await sendQuickMail({
      checkedItems,
      latitude: String(latitude),
      longitude: String(longitude),
      address,
    });

    if (response) {
      toast.success("Mail Sent Successfully");
    } else {
      toast.error("Mail Sent Failed");
    }
  };

  const handleSendWhatsapp = async () => {
    if (!singleAccident?.data) return;
    const {
      id,
      latitude,
      longitude,
      address,
      city,
      date,
      severity,
      severityInPercentage,
      image_url,
    } = singleAccident.data;
    const selectedTeam = checkedItems.find((t) => t.isChecked);
    const targetRescueNumber = selectedTeam?.phone || rescueNumber;

    setSendingWhatsapp(true);
    try {
      const res = await fetch(apiUrl("/api/v1/emails/send-whatsapp"), {
        method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            accident_id: id,
            latitude,
            longitude,
            severity: `${severity} (${severityInPercentage}%)`,
            location: address,
            city,
            date: date ? new Date(date).toLocaleString() : "",
            phone: whatsappPhone.trim() || selectedTeam?.whatsapp || "",
            rescue_number: targetRescueNumber,
            image_url: image_url || "",
          }),
        }
      );
      const result = await res.json();
      if (!res.ok) {
        toast.error(result?.message || "Failed to send WhatsApp alert");
        return;
      }
      if (result.wa_link) {
        setWhatsappLink(result.wa_link);
      }
      if (result.status === "sent") {
        toast.success(`Direct WhatsApp sent via ${result.provider}!`);
      } else {
        toast.success(
          "Opening WhatsApp with full details (add Twilio + Cloudinary keys in server/.env for automatic background send)"
        );
        if (result.wa_link && typeof window !== "undefined") {
          window.open(result.wa_link, "_blank", "noopener,noreferrer");
        }
      }
    } catch (err) {
      toast.error("Could not connect to WhatsApp alert service");
    } finally {
      setSendingWhatsapp(false);
    }
  };

  return (
    <section>
      <div className="ml-auto pb-8">
        <div>
          <fieldset className="border-4 border-dashed rounded-md">
            <legend className="pb-4 text-xl sm:text-2xl font-bold underline">
              Rescue Team &amp; WhatsApp Alert
            </legend>
            <form
              onSubmit={handleSubmit(onSubmit)}
              className="space-y-4 p-5"
            >
              <div className="sm:items-center space-y-5 sm:space-y-0 flex sm:justify-between flex-col sm:flex-row gap-4">
                <div className="sm:space-x-5 space-y-2 sm:space-y-0 items-start flex flex-col sm:flex-row flex-wrap">
                  <label className="space-x-2 flex items-center justify-center">
                    <input
                      className="w-5 h-5 inline-block"
                      type="checkbox"
                      checked={allChecked}
                      onChange={handleCheckAll}
                    />
                    <span>All</span>
                  </label>
                  {checkedItems.map((rescueTeam) => {
                    return (
                      <label
                        key={rescueTeam.id}
                        className="space-x-2 flex items-center justify-center"
                      >
                        <input
                          className="w-5 h-5 inline-block"
                          type="checkbox"
                          id={rescueTeam.id}
                          checked={rescueTeam.isChecked}
                          onChange={() => {
                            handleCheckboxChangeFinal(rescueTeam.id);
                          }}
                        />
                        <span>
                          {rescueTeam.name}{" "}
                          <span className="text-xs font-semibold text-red-600 bg-red-100 px-1.5 py-0.5 rounded">
                            {rescueTeam.phone}
                          </span>
                        </span>
                      </label>
                    );
                  })}
                </div>

                <div className="flex flex-wrap gap-2 sm:ml-auto">
                  <Button
                    type="button"
                    variant="destructive"
                    asChild
                  >
                    <a href={`tel:${rescueNumber}`}>
                      <Phone className="w-4 h-4 mr-2" />
                      Call {rescueNumber}
                    </a>
                  </Button>
                  <Button
                    type="submit"
                    disabled={isLoading || !singleAccident?.data}
                  >
                    Quick Mail
                  </Button>
                </div>
              </div>

              <div className="pt-3 border-t flex flex-col sm:flex-row gap-3 items-stretch sm:items-center">
                <input
                  type="text"
                  value={whatsappPhone}
                  onChange={(e) => setWhatsappPhone(e.target.value)}
                  placeholder="WhatsApp number (e.g. +923001234567)"
                  className="px-3 py-2 rounded-md border bg-white text-sm flex-1 outline-none"
                />
                <Button
                  type="button"
                  onClick={handleSendWhatsapp}
                  disabled={
                    isLoading || !singleAccident?.data || sendingWhatsapp
                  }
                  className="bg-green-600 hover:bg-green-700 text-white"
                >
                  <MessageCircle className="w-4 h-4 mr-2" />
                  {sendingWhatsapp ? "Sending..." : "WhatsApp Alert"}
                </Button>
                <CopyImageButton
                  imageUrl={resolveImageUrl(singleAccident?.data?.image_url)}
                />
                {(whatsappLink || singleAccident?.data?.whatsappLink) && (
                  <a
                    href={whatsappLink || singleAccident?.data?.whatsappLink}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-sm font-semibold text-green-700 underline text-center px-2"
                  >
                    Open in WhatsApp
                  </a>
                )}
              </div>
            </form>
          </fieldset>
        </div>
      </div>
      <div>
        {isLoading ? (
          <>Loading...</>
        ) : (
          <>
            <h2 className="text-xl sm:text-2xl pb-5 font-bold underline">
              Accident Details
            </h2>
            <div>
              {/* Other details section */}
              <GridContainer className="items-stretch">
                <div className="bg-white shadow-sm p-5 break-all">
                  <h3 className="font-bold text-xl pb-1 underline">Address</h3>
                  <p>{singleAccident?.data?.address}</p>
                </div>
                <div className="bg-white shadow-sm p-5 break-all">
                  <h3 className="font-bold text-xl pb-1 underline">
                    Longitude
                  </h3>
                  {singleAccident?.data?.longitude}
                </div>
                <div className="bg-white shadow-sm p-5 break-all">
                  <h3 className="font-bold text-xl pb-1 underline">Latitude</h3>
                  {singleAccident?.data?.latitude}
                </div>
                <div className="bg-white shadow-sm p-5 break-all">
                  <h3 className="font-bold text-xl pb-1 underline">Severity</h3>
                  {singleAccident?.data?.severity}
                </div>
                <div className="bg-white shadow-sm p-5 break-all">
                  <h3 className="font-bold text-xl pb-1 underline">
                    Severity In Percentage
                  </h3>
                  {singleAccident?.data?.severityInPercentage} %
                </div>
                <div className="bg-white shadow-sm p-5 break-all">
                  <h3 className="font-bold text-xl pb-1 underline">Date</h3>
                  {singleAccident?.data?.date}
                </div>
                <div className="bg-white shadow-sm p-5 break-all">
                  <h3 className="font-bold text-xl pb-1 underline">
                    Rescue Helpline
                  </h3>
                  <p className="font-bold text-red-600">{rescueNumber}</p>
                </div>
              </GridContainer>
            </div>
            {/* Map Section */}
            <div className="pt-8 space-y-8">
              <CustomMap
                latitude={singleAccident?.data?.latitude}
                longitude={singleAccident?.data?.longitude}
                address={singleAccident?.data?.address}
              />
            </div>
            <div className="pt-8 space-y-8">
              <h2 className="text-xl sm:text-2xl font-bold underline">
                Accident Images
              </h2>
              <div>
                {singleAccident?.data?.image_url && (
                  <Image
                    src={resolveImageUrl(singleAccident?.data?.image_url)}
                    width={1000}
                    height={600}
                    alt={""}
                    className="w-full h-full object-cover rounded-md"
                  />
                )}
              </div>
            </div>
          </>
        )}
      </div>
    </section>
  );
}
