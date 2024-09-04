import { Boundary, BoundType, NumberRange, Numerical } from "@/app/api_framework/Numerics";
import { Ordbocker2DB, Ordbocker4DB, Ordbocker_Attribute, Ordbocker_Attribute_Item, Ordbocker_Verified } from "@/app/api_framework/OrdbockerxStructure";
import { NextResponse } from "next/server";
import fs from "node:fs";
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
  const sampleURL: URL = new URL(request.url);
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
      if (input.isComputing) {
      }
      const output: Ordbocker4DB = {
        data: {
          costTotal: 1.0,
          costBattery: 2.0,
          costGrid: 3.0,
          solarUtilisation: 4.0,
        },
        charts: [],
      };
      response = {
        data: output,
        feedback: [{ key: "api", messages: ["Request fulfilled."] }],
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

type ResponsePOST = {
  isSuccess?: boolean;
  data?: Ordbocker4DB;
  feedback: { key: string; messages: string[] }[];
};
