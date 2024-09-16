import prisma from "@/app/api_framework/PrismaClient";
import { Ordbocker4DB, SimulationItem } from "@/app/api_framework/OrdbockerxStructure";

class PrismaHandler {
  private static instance: PrismaHandler;
  public static getInstance(): PrismaHandler {
    if (!PrismaHandler.instance) {
      PrismaHandler.instance = new PrismaHandler();
    }
    return PrismaHandler.instance;
  }

  private queue: any[] = [];
  private isProcessing = false;

  constructor() {}

  isQueueing(): boolean {
    return this.isProcessing;
  }

  enqueueWriteRequest(...writeFunctions: any[]): void {
    this.queue.push(...writeFunctions);
    if (!this.isProcessing) {
      this.processQueue();
    }
  }

  clear() {
    this.queue = [];
  }

  private async processQueue(): Promise<void> {
    this.isProcessing = this.queue.length > 0;
    if (this.isProcessing) {
      const initialCount: number = this.queue.length;
      try {
        await prisma.$connect();
        await prisma.$transaction(this.queue.slice(0, initialCount));
        await prisma.$disconnect();
        this.queue = this.queue.slice(initialCount);
        await new Promise((resolve) => setTimeout(resolve, 500));
      } catch (error) {
        console.error(new Date().toLocaleString("en-GB", { timeZone: "Asia/Singapore" }) + "\n", error);
      }
      this.processQueue();
    }
  }

  async getData(isInclude: boolean): Promise<Ordbocker4DB | null> {
    await prisma.$connect();
    const data: Ordbocker4DB[] = await prisma.data.findMany({
      include: {
        timeseries: isInclude,
      },
    });
    if (data.length > 1) {
      for (let i = 0; i < data.length - 2; i++) {
        this.enqueueWriteRequest(
          prisma.data.delete({
            where: { id: data[i].id },
          })
        );
      }
    }
    await prisma.$disconnect();
    return data.length === 0 ? null : data[data.length - 1];
  }

  async POST_DataVerifierContent(): Promise<{ data: Ordbocker4DB[]; status: SimulationItem | null }> {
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
    return { data: transaction[0] as Ordbocker4DB[], status: transaction[1] as SimulationItem | null };
  }
}

export default PrismaHandler.getInstance();
