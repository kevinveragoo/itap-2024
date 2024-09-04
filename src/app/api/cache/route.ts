import EnvironmentHandler from "@/app/api_handlers/EnvironmentHandler";
import { NextResponse } from "next/server";
import fs from "node:fs";
import path from "node:path";

export async function GET(request: Request) {
  const sampleURL: URL = new URL(request.url);
  let response: ResponseGET | undefined = undefined;
  let responseCode: number = 0;

  if (sampleURL.searchParams.size === 1 && sampleURL.searchParams.has("cacheId")) {
    const cacheId: string | null = sampleURL.searchParams.get("cacheId");
    if (cacheId !== null && cacheId.length > 0 && fs.existsSync(path.join(EnvironmentHandler.general.cacheDirectory, cacheId + ".txt"))) {
      response = {
        isSuccess: true,
        feedback: [{ key: "api", messages: ["Cache retrieved."] }],
        data: fs.readFileSync(path.join(EnvironmentHandler.general.cacheDirectory, cacheId + ".txt"), "utf-8"),
      };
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

export async function POST(request: Request) {
  const sampleURL: URL = new URL(request.url);
  let response: ResponsePOST | undefined = undefined;
  let responseCode: number = 0;
  let requestRAW: string = "";
  try {
    requestRAW = await request.text();
  } catch (err: any) {}
  //to be changed
  if (sampleURL.searchParams.size === 1 && sampleURL.searchParams.has("cacheId") && requestRAW.length > 0) {
    const cacheId: string | null = sampleURL.searchParams.get("cacheId");
    if (cacheId !== null && cacheId.length > 0) {
      fs.mkdirSync(EnvironmentHandler.general.cacheDirectory, { recursive: true });
      const outputPath: string = path.join(EnvironmentHandler.general.cacheDirectory, cacheId + ".txt");
      fs.writeFileSync(outputPath, requestRAW, {
        flag: "w",
      });
      response = {
        isSuccess: true,
        feedback: [{ key: "api", messages: ["Item cached."] }],
      };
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

export async function DELETE(request: Request) {
  const sampleURL: URL = new URL(request.url);
  let response: ResponseDELETE | undefined = undefined;
  let responseCode: number = 0;
  fs.rmSync(EnvironmentHandler.general.cacheDirectory);
  response = {
    isSuccess: true,
    feedback: [{ key: "api", messages: ["Cache cleared."] }],
  };

  return NextResponse.json(response, { status: responseCode });
}

type ResponseGET = {
  isSuccess?: boolean;
  data?: string;
  feedback: { key: string; messages: string[] }[];
};

type ResponsePOST = {
  isSuccess?: boolean;
  feedback: { key: string; messages: string[] }[];
};

type ResponseDELETE = {
  isSuccess?: boolean;
  feedback: { key: string; messages: string[] }[];
};
