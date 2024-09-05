import prisma from "@/app/api_framework/PrismaClient";

export async function scheduleCron() {
  if (process.env.NEXT_RUNTIME === "nodejs") {
    await prisma.$connect();
    await prisma.data.deleteMany({});
    await prisma.$disconnect();
  }
}
