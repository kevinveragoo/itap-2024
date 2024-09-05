export const dynamic = "force-dynamic";
import { Boundary, BoundType, NumberRange } from "@/app/api_framework/Numerics";
import { Ordbocker2DB, Ordbocker4DB, Ordbocker4DB_ChartItem, Ordbocker_Attribute, Ordbocker_Verified, SimulationItem } from "@/app/api_framework/OrdbockerxStructure";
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
  await prisma.$connect();
  const data: Ordbocker4DB[] = await prisma.data.findMany({
    include: {
      timeseries: true,
    },
  });
  await prisma.$disconnect();
  if (data.length === 0) {
    return NextResponse.json(
      {
        isSuccess: false,
        feedback: [{ key: "api", messages: ["No result found."] }],
      },
      { status: 200 }
    );
  } else {
    return NextResponse.json(
      {
        isSuccess: true,
        data: data[data.length - 1],
        feedback: [{ key: "api", messages: ["Found most recent results."] }],
      },
      { status: 200 }
    );
  }
}

export async function POST(request: Request) {
  let requestJSON: any | undefined = undefined;
  try {
    requestJSON = await request.json();
  } catch (err: any) {}

  //to be changed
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
      await prisma.$connect();
      const transaction: any[] = await prisma.$transaction([
        prisma.data.findMany({
          include: {
            timeseries: true,
          },
        }),
        prisma.simulation.findFirst({
          where: {
            id: "simulation",
          },
        }),
      ]);
      await prisma.$disconnect();

      const data: Ordbocker4DB[] = transaction[0] as Ordbocker4DB[];
      const status: SimulationItem | null = transaction[1] as SimulationItem | null;

      if (status === null || !status.isComputing) {
        simulate(input, data, status);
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

async function simulate(input: Ordbocker2DB, data: Ordbocker4DB[], status: SimulationItem | null) {
  const newStatus: SimulationItem = await (status === null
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
          id: status.id,
        },
        data: {
          isComputing: true,
          requestTime: new Date(),
          stderr: "",
          stdout: "",
          isClosed: false,
        },
      }));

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
  const args: string[] = [
    EnvironmentHandler.simulation.powerflow_scriptPath,
    String(input.batteryEnergy),
    String(input.costBattery),
    String(input.costGrid),
    String(input.evaluationYears),
    path.join(EnvironmentHandler.simulation.profileDirectory, "20240601-IGS-Generation-Profile.csv"),
    path.join(EnvironmentHandler.simulation.profileDirectory, "SRLP 2024.xlsx"),
    path.join(EnvironmentHandler.simulation.outputDirectory, EnvironmentHandler.simulation.output_cost),
    path.join(EnvironmentHandler.simulation.outputDirectory, EnvironmentHandler.simulation.output_timeseries),
  ];
  fs.mkdirSync(EnvironmentHandler.simulation.outputDirectory, { recursive: true });
  console.log(args);

  const spawnProcess = child_process.spawn(header, args);
  spawnProcess.stderr.on("data", (data: any) => {
    PrismaHandler.enqueueWriteRequest(
      prisma.simulation.update({
        where: {
          id: newStatus.id,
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
          id: newStatus.id,
        },
        data: {
          stdout: String(data),
        },
      })
    );
  });
  spawnProcess.on("close", async (code: number) => {
    const timeseries: Ordbocker4DB_ChartItem[] = [];
    (await csv2json().fromString(String(fs.readFileSync(path.join(EnvironmentHandler.simulation.outputDirectory, EnvironmentHandler.simulation.output_timeseries))))).forEach((x: any) => {});
    const computedCost: any = JSON.parse(fs.readFileSync(path.join(EnvironmentHandler.simulation.outputDirectory, EnvironmentHandler.simulation.output_cost), "utf-8"));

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
          id: newStatus.id,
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
  'Yearly Power Cost [S$]': 111111000,
  'One-Off Battery Cost [S$]': 111111000,
  'Yearly Grid Electricity Cost [S$]': 0,
  'Solar Utilization [%]': 99.99999425712356
*/
type ResponsePOST = {
  isSuccess?: boolean;
  data?: Ordbocker4DB;
  feedback: { key: string; messages: string[] }[];
};
