export type RescueTeam = {
  id: string;
  name: string;
  email: string;
  phone: string;
  whatsapp: string;
  isChecked: boolean;
};

const defaultWhatsapp = process.env.NEXT_PUBLIC_WHATSAPP_TO || "";

export const rescueTeamLists: RescueTeam[] = [
  {
    id: "rescue1122",
    name: "Rescue 1122",
    email: "rescue1122@example.com",
    phone: "1122",
    whatsapp: defaultWhatsapp,
    isChecked: true,
  },
  {
    id: "ambulance",
    name: "Ambulance",
    // email: "ebrajambulance@gmail.com",
    email: "samundrapoudel4@gmail.com",
    phone: "1122",
    whatsapp: defaultWhatsapp,
    isChecked: false,
  },
  {
    id: "firebrigade",
    name: "Fire Brigade",
    // email: "ebrajfire@dispostable.com",
    email: "saugatpc1@gmail.com",
    phone: "16",
    whatsapp: defaultWhatsapp,
    isChecked: false,
  },
  {
    id: "police",
    name: "Police",
    // email: "ebrajpolice@gmail.com",
    email: "hashoneonehash@gmail.com",
    phone: "15",
    whatsapp: defaultWhatsapp,
    isChecked: false,
  },
];
