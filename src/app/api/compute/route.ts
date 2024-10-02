export const dynamic = "force-dynamic";
import { Boundary, BoundType, NumberRange } from "@/app/api_framework/Numerics";
import { Ordbocker2DB, Ordbocker4DB, Ordbocker4DB_TimeSeries, Ordbocker_Attribute, Ordbocker_Verified, SimulationItem } from "@/app/api_framework/OrdbockerxStructure";
import { verifyinput } from "@/app/api_framework/OrdbockerxUtils";
import prisma from "@/app/api_framework/PrismaClient";
import EnvironmentHandler from "@/app/api_handlers/EnvironmentHandler";
import PrismaHandler from "@/app/api_handlers/PrismaHandler";
import { profileId_BackEnd } from "@/app/enumeration/EnumerationxHashMap";
import csv2json from "csvtojson";
import { NextResponse } from "next/server";
import child_process from "node:child_process";
import fs from "node:fs";
import path from "node:path";

const attribute_input: Ordbocker_Attribute = {
  key: "data",
  attributes: [
    { key: "profileId", boundary: new Boundary(false, BoundType.StringStrict, undefined), isMandatory: true },
    { key: "timestamp", boundary: new Boundary(false, BoundType.DateTime), isMandatory: true },
    { key: "batteryEnergy", boundary: new Boundary(true, undefined, NumberRange.NonZeroPositive), isMandatory: true },
    { key: "batteryLife", boundary: new Boundary(true, undefined, NumberRange.NonZeroPositive), isMandatory: true },
    { key: "batteryCost", boundary: new Boundary(true, undefined, NumberRange.NonZeroPositive), isMandatory: true },
    { key: "gridCost", boundary: new Boundary(true, undefined, NumberRange.NonZeroPositive), isMandatory: true },
  ],
};
export async function GET(request: Request) {
  const data: Ordbocker4DB | null = await PrismaHandler.getData(true);
  return NextResponse.json(
    {
      isSuccess: data !== null,
      data: data ?? undefined,
      feedback: [{ key: "api", messages: [data === null ? "No result found." : "Result found."] }],
    },
    { status: 200 }
  );
}

export async function POST(request: Request) {
  const sampleURL: URL = new URL(request.url);
  let requestJSON: any | undefined = undefined;
  try {
    requestJSON = await request.json();
  } catch (err: any) {}

  if (sampleURL.searchParams.size <= 1 && requestJSON !== undefined && Object.keys(requestJSON).length > 0) {
    const isSimulationSync: boolean = sampleURL.searchParams.has("sync") ? sampleURL.searchParams.get("sync") === "1" : true;

    const input: Ordbocker2DB = requestJSON as Ordbocker2DB;
    const input_verified: Ordbocker_Verified = verifyinput(input, attribute_input);

    if (!profileId_BackEnd.includes(input.profileId)) {
      input_verified.messages.push("profileId is invalid.");
    }

    if (input_verified.messages.length > 0) {
      return NextResponse.json(
        {
          feedback: [
            { key: "api", messages: ["Invalid request."] },
            { key: input_verified.key, messages: input_verified.messages },
          ],
        },
        { status: 403 }
      );
    } else {
      const prepInfo: { data: Ordbocker4DB[]; status: SimulationItem | null } = await PrismaHandler.POST_DataVerifierContent();
      const spawnInfo: { status: SimulationItem; header: string; args: string[] } | undefined = await simulation_prep(input, prepInfo);
      if (spawnInfo === undefined) {
        return NextResponse.json(
          {
            isSuccess: true,
            feedback: [{ key: "api", messages: ["Python is missing."] }],
          },
          { status: 403 }
        );
      } else if (isSimulationSync) {
        const result: Ordbocker4DB | null = await simulate_sync(spawnInfo);
        return NextResponse.json(
          {
            isSuccess: result !== null,
            data: result ?? undefined,
            feedback: [{ key: "api", messages: [result === null ? "No result found." : "Simulation completed."] }],
          },
          { status: 200 }
        );
      } else if (prepInfo.status === null || !prepInfo.status.isComputing) {
        simulate_async(spawnInfo);
        return NextResponse.json(
          {
            isSuccess: true,
            feedback: [{ key: "api", messages: ["Simulation started."] }],
          },
          { status: 200 }
        );
      } else {
        return NextResponse.json(
          {
            isSuccess: false,
            feedback: [{ key: "api", messages: ["There is an ongoing simulation."] }],
          },
          { status: 200 }
        );
      }
    }
  }

  return NextResponse.json(
    {
      isSuccess: false,
      feedback: [{ key: "api", messages: ["Invalid request."] }],
    },
    { status: 400 }
  );
}

async function simulation_prep(
  input: Ordbocker2DB,
  prepInfo: { data: Ordbocker4DB[]; status: SimulationItem | null }
): Promise<{ status: SimulationItem; header: string; args: string[] } | undefined> {
  const os = require("node:os");
  const platformOS: string = os.platform();

  let header: string = "";
  let CLI: string = "";
  switch (platformOS) {
    case "darwin":
      header = "python3";
      CLI = "which";
      break;
    case "linux":
      header = "python3";
      CLI = "which";
      break;
    case "win32":
      header = "python";
      CLI = "where";
      break;
  }

  if (String(child_process.execSync(CLI + " " + header)) !== "INFO: Could not find files for the given pattern(s).") {
    fs.mkdirSync(EnvironmentHandler.simulation.outputDirectory, { recursive: true });
    return {
      status: await (prepInfo.status === null
        ? prisma.simulation.create({
            data: {
              isComputing: true,
              requestTime: new Date(),
              stderr: "",
              stdout: "",
              isClosed: false,
            },
          })
        : prisma.simulation.update({
            where: {
              id: prepInfo.status.id,
            },
            data: {
              isComputing: true,
              requestTime: new Date(),
              stderr: "",
              stdout: "",
              isClosed: false,
            },
          })),
      header: header,
      args: [EnvironmentHandler.simulation.powerflow_scriptPath, input.profileId, String(input.batteryEnergy), String(input.batteryLife), String(input.batteryCost), String(input.gridCost)],
    };
  } else {
    return undefined;
  }
}

async function simulate_sync(spawnInfo: { status: SimulationItem; header: string; args: string[] }): Promise<Ordbocker4DB | null> {
  console.log(spawnInfo.args);
  child_process.execSync(
    spawnInfo.header +
      " " +
      spawnInfo.args
        .map((x: string) => {
          return '"' + x + '"';
        })
        .join(" ")
  );

  const standardDate: Date = new Date();
  standardDate.setHours(0);
  standardDate.setMinutes(0);
  standardDate.setSeconds(0);
  standardDate.setMilliseconds(0);

  const computedCost: any = JSON.parse(fs.readFileSync(path.join(EnvironmentHandler.simulation.outputDirectory, EnvironmentHandler.simulation.output_cost), "utf-8"));
  const timeseries: Ordbocker4DB_TimeSeries[] = (
    await csv2json().fromString(String(fs.readFileSync(path.join(EnvironmentHandler.simulation.outputDirectory, EnvironmentHandler.simulation.output_timeseries))))
  ).map((x: { [key: string]: any }) => {
    return {
      timestamp: new Date(standardDate.getTime() + Number(x["Time [h]"]) * 60 * 60 * 1000),
      loadDemand: Number(x["Load Power [MW]"]),
      solarPower: Number(x["Solar Power [MW]"]),
      solarUtilisedPower: Number(x["Utilized Solar Power [MW]"]),
      solarUtilisation: Number(x["Solar Utilization [%]"]),
      gridPower: Number(x["Grid Power [MW]"]),
      batteryChargePower: Number(x["Battery Charging Power [MW]"]),
      batterySOC: Number(x["Battery State of Charge [%]"]),
      batteryCellVoltage: Number(x["Battery Cell Voltage [V]"]),
    };
  });
  //const chart: Ordbocker4DB_Chart =;
  await prisma.$connect();
  const responses = await prisma.$transaction([
    prisma.data.create({
      data: {
        solarUtilisation: computedCost["Avg Solar Utilization [%]"],
        costBattery: computedCost["One-Off Battery Cost [S$]"],
        annualCostGrid: computedCost["Yearly Grid Electricity Cost [S$]"],
        annualCostTotal: computedCost["Yearly Total Power Cost [S$]"],
        timeseries: {
          create: timeseries,
        },
      },
      include: {
        timeseries: true,
      },
    }),
    prisma.simulation.update({
      where: {
        id: spawnInfo.status.id,
      },
      data: {
        isComputing: false,
        isClosed: true,
        endTime: new Date(),
        code: 999,
      },
    }),
  ]);
  await prisma.$disconnect();

  return responses[0] as Ordbocker4DB;
}

async function simulate_async(spawnInfo: { status: SimulationItem; header: string; args: string[] }) {
  const spawnProcess = child_process.spawn(spawnInfo.header, spawnInfo.args);
  spawnProcess.stderr.on("data", (data: any) => {
    PrismaHandler.enqueueWriteRequest(
      prisma.simulation.update({
        where: {
          id: spawnInfo.status.id,
        },
        data: {
          stderr: String(data),
          endTime: new Date(),
          isComputing: false,
        },
      })
    );
  });
  spawnProcess.stdout.on("data", (data: any) => {
    PrismaHandler.enqueueWriteRequest(
      prisma.simulation.update({
        where: {
          id: spawnInfo.status.id,
        },
        data: {
          stdout: String(data),
        },
      })
    );
  });
  spawnProcess.on("close", async (code: number) => {
    const standardDate: Date = new Date();
    standardDate.setHours(0);
    standardDate.setMinutes(0);
    standardDate.setSeconds(0);
    standardDate.setMilliseconds(0);

    const computedCost: any = JSON.parse(fs.readFileSync(path.join(EnvironmentHandler.simulation.outputDirectory, EnvironmentHandler.simulation.output_cost), "utf-8"));
    const timeseries: Ordbocker4DB_TimeSeries[] = (
      await csv2json().fromString(String(fs.readFileSync(path.join(EnvironmentHandler.simulation.outputDirectory, EnvironmentHandler.simulation.output_timeseries))))
    ).map((x: { [key: string]: any }) => {
      return {
        timestamp: new Date(standardDate.getTime() + Number(x["Time [h]"]) * 60 * 60 * 1000),
        loadDemand: Number(x["Load Power [MW]"]),
        solarPower: Number(x["Solar Power [MW]"]),
        solarUtilisedPower: Number(x["Utilized Solar Power [MW]"]),
        solarUtilisation: Number(x["Solar Utilization [%]"]),
        gridPower: Number(x["Grid Power [MW]"]),
        batteryChargePower: Number(x["Battery Charging Power [MW]"]),
        batterySOC: Number(x["Battery State of Charge [%]"]),
        batteryCellVoltage: Number(x["Battery Cell Voltage [V]"]),
      };
    });

    PrismaHandler.enqueueWriteRequest(
      prisma.data.create({
        data: {
          solarUtilisation: computedCost["Avg Solar Utilization [%]"],
          costBattery: computedCost["One-Off Battery Cost [S$]"],
          annualCostGrid: computedCost["Yearly Grid Electricity Cost [S$]"],
          annualCostTotal: computedCost["Yearly Total Power Cost [S$]"],
          timeseries: {
            create: timeseries,
          },
        },
      }),
      prisma.simulation.update({
        where: {
          id: spawnInfo.status.id,
        },
        data: {
          isComputing: false,
          isClosed: true,
          endTime: new Date(),
          code: code,
        },
      })
    );
  });
}
/*
function Convert_4DB2FE(input: Ordbocker4DB): Ordbocker4FE {
  const standardDate: Date = new Date();
  standardDate.setHours(0);
  standardDate.setMinutes(0);
  standardDate.setSeconds(0);
  standardDate.setMilliseconds(0);

  const timeseries24: Ordbocker4DB_TimeSeries[] = [];
  for (let i = 0; i < 24; i++) {
    standardDate.setHours(i);
    const result: { index: number; difference: number; timestamp: Date } = input.timeseries
      .map((x: Ordbocker4DB_TimeSeries, index: number) => {
        return { index: index, difference: Math.abs(standardDate.getTime() - x.timestamp.getTime()), timestamp: standardDate };
      })
      .sort(
        (
          a: {
            index: number;
            difference: number;
          },
          b: {
            index: number;
            difference: number;
          }
        ) => {
          return a.difference - b.difference;
        }
      )[0];

    const foundItem: Ordbocker4DB_TimeSeries = input.timeseries[result.index];
    foundItem.timestamp = new Date(result.timestamp);
    timeseries24.push(foundItem);
  }
  input.timeseries = timeseries24;

  const charts: Ordbocker4FE_Chart = {
    label: timeseries24.map((x: Ordbocker4DB_TimeSeries) => {
      return x.timestamp;
    }),
    loadDemand: timeseries24.map((x: Ordbocker4DB_TimeSeries) => {
      return x.loadDemand;
    }),
    solarPower: timeseries24.map((x: Ordbocker4DB_TimeSeries) => {
      return x.solarPower;
    }),
  };

  return {
    id: input.id,
    costTotal: input.costTotal,
    costBattery: input.costBattery,
    costGrid: input.costGrid,
    solarUtilisation: input.solarUtilisation,
    timeseries: timeseries24,
    chart: charts,
  };
}
*/
