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
  costBattery: number;
  costGrid: number;
  evaluationYears: number;
}

export interface Ordbocker4DB {
  id: number;
  costTotal: number;
  costBattery: number;
  costGrid: number;
  solarUtilisation: number;
  timeseries: Ordbocker4DB_TimeSeries[];
}

export interface Ordbocker4DB_TimeSeries {
  timestamp: Date;
  loadDemand: number; // MW
  solarPower: number; // MW
  solarUtilised: number; // MW
  gridPower: number; // MW
  chargePower: number; // MW
  cellVoltage: number; // V
  SOC: number; // %
}

export interface Ordbocker4FE extends Ordbocker4DB {
  chart: Ordbocker4FE_Chart;
}

export interface Ordbocker4FE_Chart {
  label: Date[];
  loadDemand: number[]; // MW
  solarPower: number[]; // MW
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
