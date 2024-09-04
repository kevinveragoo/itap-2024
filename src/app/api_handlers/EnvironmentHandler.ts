class EnvironmentHandler {
  private static instance: EnvironmentHandler;
  public static getInstance(): EnvironmentHandler {
    if (!EnvironmentHandler.instance) {
      EnvironmentHandler.instance = new EnvironmentHandler();
    }
    return EnvironmentHandler.instance;
  }

  readonly general: Environment_General = new Environment_General();
}

class Environment_General {
  readonly cacheDirectory: string = "public/cache";

  constructor() {
    if (process.env.NEXT_RUNTIME === "nodejs") {
      const nodePath = require("node:path");
      this.cacheDirectory = nodePath.resolve(process.env.general_cacheDirectory ?? this.cacheDirectory);
    }
  }
}

export default EnvironmentHandler.getInstance();
