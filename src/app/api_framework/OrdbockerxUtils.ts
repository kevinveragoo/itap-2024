import { Ordbocker_Attribute, Ordbocker_Attribute_Item, Ordbocker_Verified } from "@/app/api_framework/OrdbockerxStructure";
import { BoundType, Numerical } from "@/app/api_framework/Numerics";

export function verifyinput(input: any, attribute: Ordbocker_Attribute, key: string = ""): Ordbocker_Verified {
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
