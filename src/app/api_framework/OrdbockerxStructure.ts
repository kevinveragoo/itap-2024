import { Boundary } from "@/app/api_framework/Numerics";

export interface Ordbocker2DB {
  timestamp: Date;
  isComputing: boolean;
  batteryEnergy: number;
  costBattery: number;
  costGrid: number;
  evaluationYears: number;
}

export interface Ordbocker4DB {
  data: Ordbocker4DB_Data;
  charts: Ordbocker4DB_Chart[];
}

export interface Ordbocker4DB_Data {
  costTotal: number;
  costBattery: number;
  costGrid: number;
  solarUtilisation: number;
}

export interface Ordbocker4DB_Chart {
  timestamp: Date;
  loadDemand: number; // MW
  solarPower: number; // MW
  solarUtilised: number; // MW
  gridPower: number; // MW
  chargePower: number; // MW
  cellVoltage: number; // V
  SOC: number; // %
}

export interface Ordbocker_Attribute {
  key: string;
  attributes: Ordbocker_Attribute_Item[];
}

export interface Ordbocker_Attribute_Item {
  key: string;
  boundary: Boundary;
  isMandatory: boolean;
}

export interface Ordbocker_Verified {
  key: string;
  messages: string[];
}
