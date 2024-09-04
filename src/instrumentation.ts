import { scheduleCron } from "@/app/api_framework/Scheduler";

export async function register() {
  scheduleCron();
}
