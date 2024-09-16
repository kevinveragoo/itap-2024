export const profileId_BackEnd: Map<string, ProfileInfo> = new Map<string, ProfileInfo>([
  ["1", { solarProfile: "20240601-IGS-Generation-Profile.csv", demandProfile: "SRLP 2024.xlsx" }],
  ["2", { solarProfile: "20240601-IGS-Generation-Profile.csv", demandProfile: "Consumption-hourly-8947665579-03-Sep-2024.csv" }],
]);

export interface ProfileInfo {
  solarProfile: string;
  demandProfile: string;
}

export const profileId_FrontEnd: Map<string, string> = new Map<string, string>([
  ["1", "Residential Load"],
  ["2", "Industrial Load"],
]);
