import prisma from "@/app/api_framework/PrismaClient";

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
}

export default PrismaHandler.getInstance();
