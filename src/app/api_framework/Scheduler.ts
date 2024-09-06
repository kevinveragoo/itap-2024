import prisma from "@/app/api_framework/PrismaClient";
import PrismaHandler from "@/app/api_handlers/PrismaHandler";

export async function scheduleCron() {
  if (process.env.NEXT_RUNTIME === "nodejs") {
    PrismaHandler.enqueueWriteRequest(prisma.data.deleteMany({}), prisma.simulation.deleteMany({}));
  }
}
