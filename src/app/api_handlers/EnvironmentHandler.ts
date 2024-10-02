class EnvironmentHandler {
  private static instance: EnvironmentHandler;
  public static getInstance(): EnvironmentHandler {
    if (!EnvironmentHandler.instance) {
      EnvironmentHandler.instance = new EnvironmentHandler();
    }
    return EnvironmentHandler.instance;
  }

  readonly general: Environment_General = new Environment_General();
  readonly simulation: Environment_Simulation = new Environment_Simulation();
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

class Environment_Simulation {
  readonly computationDirectory: string = "src/compute";
  readonly profileDirectory: string = "src/compute/profiles";
  readonly outputDirectory: string = "src/compute/data-misc/itap2024";
  readonly output_cost: string = "out-cost.json";
  readonly output_timeseries: string = "out-time-series.csv";
  readonly powerflow_scriptPath: string = "src/compute/itap2024.py";

  constructor() {
    if (process.env.NEXT_RUNTIME === "nodejs") {
      const nodePath = require("node:path");
      this.computationDirectory = nodePath.resolve(process.env.simulation_computationDirectory ?? this.computationDirectory);
      this.profileDirectory = process.env.simulation_profileDirectory ?? this.profileDirectory;
      this.outputDirectory = process.env.simulation_outputDirectory ?? this.outputDirectory;
      this.output_cost = process.env.simulation_output_cost ?? this.output_cost;
      this.output_timeseries = process.env.simulation_output_timeseries ?? this.output_timeseries;
      this.powerflow_scriptPath = nodePath.resolve(process.env.simulation_powerflow_scriptPath ?? this.powerflow_scriptPath);
    }
  }
}

export default EnvironmentHandler.getInstance();
