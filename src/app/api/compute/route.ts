export const dynamic = "force-dynamic";
import { Boundary, BoundType, NumberRange } from "@/app/api_framework/Numerics";
import {
  Ordbocker2DB,
  Ordbocker4DB,
  Ordbocker4FE_Chart,
  Ordbocker4DB_TimeSeries,
  Ordbocker4FE,
  Ordbocker_Attribute,
  Ordbocker_Verified,
  SimulationItem,
} from "@/app/api_framework/OrdbockerxStructure";
import { verifyinput } from "@/app/api_framework/OrdbockerxUtils";
import prisma from "@/app/api_framework/PrismaClient";
import EnvironmentHandler from "@/app/api_handlers/EnvironmentHandler";
import PrismaHandler from "@/app/api_handlers/PrismaHandler";
import { NextResponse } from "next/server";
import child_process from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import csv2json from "csvtojson";

const attribute_input: Ordbocker_Attribute = {
  key: "data",
  attributes: [
    { key: "timestamp", boundary: new Boundary(false, BoundType.DateTime), isMandatory: true },
    { key: "batteryEnergy", boundary: new Boundary(false, undefined, NumberRange.NonZeroPositive), isMandatory: true },
    { key: "costBattery", boundary: new Boundary(false, undefined, NumberRange.NonZeroPositive), isMandatory: true },
    { key: "costGrid", boundary: new Boundary(false, undefined, NumberRange.NonZeroPositive), isMandatory: true },
    { key: "evaluationYears", boundary: new Boundary(false, undefined, NumberRange.NonZeroPositive), isMandatory: true },
  ],
};
export async function GET(request: Request) {
  const sampleURL: URL = new URL(request.url);
  if (sampleURL.searchParams.has("timestamp")) {
    const DateTime = Number(sampleURL.searchParams.get("timestamp"));
    if (!isNaN(DateTime)) {
      const data: Ordbocker4DB | null = await PrismaHandler.getData(true);
      if (data === null) {
        return NextResponse.json(
          {
            isSuccess: false,
            feedback: [{ key: "api", messages: ["No result found."] }],
          },
          { status: 200 }
        );
      } else {
        const DateClock = new Date(DateTime);
        data.timeseries = data.timeseries.filter((x: Ordbocker4DB_TimeSeries) => {
          return x.timestamp <= DateClock;
        });
        return NextResponse.json(
          {
            isSuccess: true,
            data: data,
            feedback: [{ key: "api", messages: ["Result found."] }],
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

export async function POST(request: Request) {
  const sampleURL: URL = new URL(request.url);
  let requestJSON: any | undefined = undefined;
  try {
    requestJSON = await request.json();
  } catch (err: any) {}

  if (requestJSON !== undefined && Object.keys(requestJSON).length > 0) {
    const input: Ordbocker2DB = requestJSON as Ordbocker2DB;
    const input_verified: Ordbocker_Verified = verifyinput(input, attribute_input);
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
      const isSimulationSync: boolean = sampleURL.searchParams.has("sync") ? sampleURL.searchParams.get("sync") === "1" : true;

      if (spawnInfo === undefined) {
        return NextResponse.json(
          {
            isSuccess: true,
            feedback: [{ key: "api", messages: ["Python is missing."] }],
          },
          { status: 403 }
        );
      } else if (isSimulationSync) {
        const result: Ordbocker4FE | null = await simulate_sync(spawnInfo);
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
      args: [
        EnvironmentHandler.simulation.powerflow_scriptPath,
        String(input.batteryEnergy),
        String(input.costBattery),
        String(input.costGrid),
        String(input.evaluationYears),
        path.join(EnvironmentHandler.simulation.profileDirectory, "20240601-IGS-Generation-Profile.csv"),
        path.join(EnvironmentHandler.simulation.profileDirectory, "SRLP 2024.xlsx"),
        path.join(EnvironmentHandler.simulation.outputDirectory, EnvironmentHandler.simulation.output_cost),
        path.join(EnvironmentHandler.simulation.outputDirectory, EnvironmentHandler.simulation.output_timeseries),
      ],
    };
  } else {
    return undefined;
  }
}

async function simulate_sync(spawnInfo: { status: SimulationItem; header: string; args: string[] }): Promise<Ordbocker4FE | null> {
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
      loadDemand: Number(x["Load Demand [MW]"]),
      solarPower: Number(x["Solar Power [MW]"]),
      solarUtilised: Number(x["Solar Utilized [MW]"]),
      gridPower: Number(x["Grid Power [MW]"]),
      chargePower: Number(x["Charge Power [MW]"]),
      cellVoltage: Number(x["Cell Voltage [V]"]),
      SOC: Number(x["State of Charge [%]"]),
    };
  });
  //const chart: Ordbocker4DB_Chart =;

  await prisma.$connect();
  const responses = await prisma.$transaction([
    prisma.data.create({
      data: {
        costTotal: computedCost["Yearly Power Cost [S$]"],
        costBattery: computedCost["One-Off Battery Cost [S$]"],
        costGrid: computedCost["Yearly Grid Electricity Cost [S$]"],
        solarUtilisation: computedCost["Solar Utilization [%]"],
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

  const response: Ordbocker4DB | null = responses[0] as Ordbocker4DB | null;
  return response === null ? null : Convert_4DB2FE(response);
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
        loadDemand: Number(x["Load Demand [MW]"]),
        solarPower: Number(x["Solar Power [MW]"]),
        solarUtilised: Number(x["Solar Utilized [MW]"]),
        gridPower: Number(x["Grid Power [MW]"]),
        chargePower: Number(x["Charge Power [MW]"]),
        cellVoltage: Number(x["Cell Voltage [V]"]),
        SOC: Number(x["State of Charge [%]"]),
      };
    });

    PrismaHandler.enqueueWriteRequest(
      prisma.data.create({
        data: {
          costTotal: computedCost["Yearly Power Cost [S$]"],
          costBattery: computedCost["One-Off Battery Cost [S$]"],
          costGrid: computedCost["Yearly Grid Electricity Cost [S$]"],
          solarUtilisation: computedCost["Solar Utilization [%]"],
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
