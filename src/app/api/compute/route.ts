import { Boundary, BoundType, NumberRange, Numerical } from "@/app/api_framework/Numerics";
import { SimulationItem, Ordbocker2DB, Ordbocker4DB, Ordbocker_Attribute, Ordbocker_Attribute_Item, Ordbocker_Verified } from "@/app/api_framework/OrdbockerxStructure";
import prisma from "@/app/api_framework/PrismaClient";
import EnvironmentHandler from "@/app/api_handlers/EnvironmentHandler";
import PrismaHandler from "@/app/api_handlers/PrismaHandler";
import { NextResponse } from "next/server";
import fs from "node:fs";
import child_process from "node:child_process";
import path from "node:path";

const attribute_input: Ordbocker_Attribute = {
  key: "data",
  attributes: [
    { key: "timestamp", boundary: new Boundary(false, BoundType.DateTime), isMandatory: true },
    { key: "isComputing", boundary: new Boundary(false, BoundType.Boolean), isMandatory: true },
    { key: "batteryEnergy", boundary: new Boundary(false, undefined, NumberRange.NonZeroPositive), isMandatory: true },
    { key: "costBattery", boundary: new Boundary(false, undefined, NumberRange.NonZeroPositive), isMandatory: true },
    { key: "costGrid", boundary: new Boundary(false, undefined, NumberRange.NonZeroPositive), isMandatory: true },
    { key: "evaluationYears", boundary: new Boundary(false, undefined, NumberRange.NonZeroPositive), isMandatory: true },
  ],
};

export async function POST(request: Request) {
  let response: ResponsePOST | undefined = undefined;
  let responseCode: number = 0;

  let requestJSON: any | undefined = undefined;
  try {
    requestJSON = await request.json();
  } catch (err: any) {}

  //to be changed
  if (requestJSON !== undefined && Object.keys(requestJSON).length > 0) {
    const input: Ordbocker2DB = requestJSON as Ordbocker2DB;
    const input_verified: Ordbocker_Verified = verifyinput(input, attribute_input);
    if (input_verified.messages.length > 0) {
      response = {
        feedback: [
          { key: "api", messages: ["Invalid request."] },
          { key: input_verified.key, messages: input_verified.messages },
        ],
      };
      responseCode = 403;
    } else {
      let prismaResponse: any[] = [];
      await prisma.$connect();
      try {
        prismaResponse = await prisma.$transaction([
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
      } catch (e) {
        console.log(e);
      }
      await prisma.$disconnect();

      const data: Ordbocker4DB[] = prismaResponse[0] as Ordbocker4DB[];
      const status: SimulationItem | null = prismaResponse[1] as SimulationItem | null;
      console.log(status);

      if (status === null || (!status.isComputing && input.isComputing)) {
        simulate(input, status);
      }

      if (data.length === 0) {
        response = {
          isSuccess: false,
          feedback: [{ key: "api", messages: ["Simulation started."] }],
        };
      } else {
        response = {
          isSuccess: false,
          data: data[data.length - 1],
          feedback: [{ key: "api", messages: ["Found most recent results."] }],
        };
      }
      responseCode = 200;
    }
  }

  if (response === undefined) {
    response = {
      feedback: [{ key: "api", messages: ["Invalid request."] }],
    };
    responseCode = 400;
  }

  return NextResponse.json(response, { status: responseCode });
}

function verifyinput(input: any, attribute: Ordbocker_Attribute, key: string = ""): Ordbocker_Verified {
  const output: Ordbocker_Verified = {
    key: key.length === 0 ? attribute.key : attribute.key + "[" + key + "]",
    messages: [],
  };

  for (let i: number = 0; i < attribute.attributes.length; i++) {
    const item: Ordbocker_Attribute_Item = attribute.attributes[i];
    if (input[item.key as keyof any] !== null && input[item.key as keyof any] !== undefined) {
      switch (item.boundary.boundCAT) {
        case BoundType.None:
          break;
        case BoundType.StringStrict:
          if (typeof input[item.key as keyof any] !== "string") {
            output.messages.push(item.key + " must be a string.");
          } else if (String(input[item.key as keyof any]).length === 0) {
            output.messages.push(item.key + " must be a non-empty string.");
          }
          break;
        case BoundType.StringRelax:
          if (typeof input[item.key as keyof any] !== "string") {
            output.messages.push(item.key + " must be a string.");
          }
          break;
        case BoundType.ArrayStrict:
          if (!Array.isArray(input[item.key as keyof any]) || input[item.key as keyof any].length === 0) {
            output.messages.push(item.key + " must be a non-empty array.");
          }
          break;
        case BoundType.ArrayRelax:
          if (!Array.isArray(input[item.key as keyof any])) {
            output.messages.push(item.key + " must be a array.");
          }
          break;
        case BoundType.DateTime:
          const parsedDate = new Date(input[item.key as keyof any]);
          if (isNaN(parsedDate.getTime())) {
            output.messages.push(item.key + " must be a valid DateTime.");
          }
          break;
        case BoundType.Boolean:
          if (typeof input[item.key as keyof any] !== "boolean") {
            output.messages.push(item.key + " must be a boolean.");
          }
          break;
        default:
          const result: Numerical = item.boundary.isCompliant(String(input[item.key as keyof any]));
          if (!result.available) {
            output.messages.push(item.key + result.message);
          }
          break;
      }
    } else if (item.isMandatory) {
      output.messages.push(item.key + " is missing.");
    }
  }
  return output;
}

async function simulate(input: Ordbocker2DB, status: SimulationItem | null) {
  const newStatus: SimulationItem = await (status === null
    ? prisma.simulation.create({
        data: {
          isComputing: true,
          requestTime: new Date(),
        },
      })
    : prisma.simulation.update({
        where: {
          id: status.id,
        },
        data: {
          isComputing: true,
          requestTime: new Date(),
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

  console.log(header);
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
  spawnProcess.on("close", (code: number) => {
    PrismaHandler.enqueueWriteRequest(
      prisma.simulation.update({
        where: {
          id: newStatus.id,
        },
        data: {
          isClosed: true,
          endTime: new Date(),
          code: code,
        },
      })
    );
  });
}

type ResponsePOST = {
  isSuccess?: boolean;
  data?: Ordbocker4DB;
  feedback: { key: string; messages: string[] }[];
};
