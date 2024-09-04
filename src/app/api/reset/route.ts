export const dynamic = "force-dynamic";
import prisma from "@/app/api_framework/PrismaClient";
import EnvironmentHandler from "@/app/api_handlers/EnvironmentHandler";
import PrismaHandler from "@/app/api_handlers/PrismaHandler";
import { NextResponse } from "next/server";
import fs from "node:fs";

export async function GET(request: Request) {
  const sampleURL: URL = new URL(request.url);
  let response: ResponseGET | undefined = undefined;
  let responseCode: number = 0;

  if (sampleURL.searchParams.size === 0) {
    await prisma.$connect();
    response = {
      data: {
        timeseries: (await prisma.timeseries.findMany()).length,
      },
      feedback: [{ key: "api", messages: ["Status of database."] }],
    };
    responseCode = 200;
    await prisma.$disconnect();
  }

  if (response === undefined) {
    response = {
      feedback: [{ key: "api", messages: ["Invalid request."] }],
    };
    responseCode = 400;
  }

  return NextResponse.json(response, { status: responseCode });
}

export async function PATCH(request: Request) {
  const sampleURL: URL = new URL(request.url);
  let response: ResponsePATCH | undefined = undefined;
  let responseCode: number = 0;

  if (sampleURL.searchParams.size === 1 && sampleURL.searchParams.has("areyousure")) {
    const areyousure: string | null = sampleURL.searchParams.get("areyousure");
    if (areyousure !== null && areyousure === "yes") {
      if (PrismaHandler.isQueueing()) {
        response = {
          feedback: [{ key: "api", messages: ["Server is busy."] }],
        };
        responseCode = 400;
      } else {
        if (fs.existsSync(EnvironmentHandler.general.cacheDirectory)) {
          fs.rmSync(EnvironmentHandler.general.cacheDirectory, { recursive: true });
        }
        await prisma.$connect();
        await prisma.$transaction([prisma.data.deleteMany(), prisma.timeseries.deleteMany()]);
        await prisma.$disconnect();

        response = {
          isReset: true,
          feedback: [{ key: "api", messages: ["Database reset."] }],
        };
        responseCode = 200;
      }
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

type ResponseGET = {
  data?: { [key: string]: number };
  feedback: { key: string; messages: string[] }[];
};

type ResponsePATCH = {
  isReset?: boolean;
  feedback: { key: string; messages: string[] }[];
};
