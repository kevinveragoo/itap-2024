import { Boundary } from "@/app/api_framework/Numerics";

export interface SimulationItem {
  id: string;
  createTime: Date;
  updateTime: Date;
  requestTime: Date;
  isComputing: boolean;
  endTime: Date | null;
  stdout: string;
  stderr: string;
  code: number;
}

export interface Ordbocker2DB {
  profileId: string;
  timestamp: Date;
  batteryEnergy: number;
  batteryLife: number;
  batteryCost: number;
  gridCost: number;
}

export interface Ordbocker4DB {
  id: number;
  solarUtilisation: number;
  costBattery: number;
  annualCostGrid: number;
  annualCostTotal: number;
  timeseries: Ordbocker4DB_TimeSeries[];
}

export interface Ordbocker4DB_TimeSeries {
  timestamp: Date;
  loadDemand: number; // MW
  solarPower: number; // MW
  solarUtilisedPower: number; // MW
  solarUtilisation: number; // %
  gridPower: number; // MW
  batteryChargePower: number; // MW
  batterySOC: number; // V
  batteryCellVoltage: number; // %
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
