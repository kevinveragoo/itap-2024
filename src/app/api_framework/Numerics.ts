export enum BoundType {
  Upper = 0,
  UpperEx,

  Lower,
  LowerEx,

  Within,
  WithinEx,
  ExWithin,
  ExWithinEx,

  Outside,
  OutsideIn,
  InOutside,
  InOutsideIn,

  StringStrict,
  StringRelax,
  ArrayStrict,
  ArrayRelax,
  DictionaryStrict,
  DictionaryRelax,
  DateTime,
  Boolean,
  None,
}

export enum NumberRange {
  NonZero = 0,
  NonZeroPositive,
  NonZeroNegative,
  ZeroPositive,
  ZeroNegative,
  Real,

  RatioPositive,
  RatioNegative,
  SelectedIndex,

  FullCircle,
  Polygon,

  Efficiency,
  TemperatureC,
  TemperatureK,

  Latitude,
  Longitude,
  TimeZone,
  Tilt,
  Azimuth,

  Unknown,
}

export class Boundary {
  boundCAT: BoundType;
  checkType: boolean;
  lower: number;
  upper: number;
  difference: number;

  constructor(checkType: boolean, boundCAT?: BoundType, numberCAT?: NumberRange, ...values: number[]) {
    this.checkType = checkType;
    if (boundCAT === undefined) {
      if (numberCAT === undefined) {
        this.boundCAT = BoundType.Within;
        this.lower = -Number.MAX_VALUE;
        this.upper = Number.MAX_VALUE;
        this.difference = Number.MAX_VALUE;
      } else {
        switch (numberCAT) {
          case NumberRange.NonZero:
            this.boundCAT = BoundType.Outside;
            this.lower = 0.0;
            this.upper = 0.0;
            this.difference = 0.0;
            break;
          case NumberRange.NonZeroPositive:
            this.boundCAT = BoundType.LowerEx;
            this.lower = 0.0;
            this.upper = Number.MAX_VALUE;
            this.difference = Number.MAX_VALUE;
            break;
          case NumberRange.NonZeroNegative:
            this.boundCAT = BoundType.UpperEx;
            this.lower = -Number.MAX_VALUE;
            this.upper = 0.0;
            this.difference = Number.MAX_VALUE;
            break;
          case NumberRange.ZeroPositive:
            this.boundCAT = BoundType.Lower;
            this.lower = 0.0;
            this.upper = Number.MAX_VALUE;
            this.difference = Number.MAX_VALUE;
            break;
          case NumberRange.ZeroNegative:
            this.boundCAT = BoundType.Upper;
            this.lower = -Number.MAX_VALUE;
            this.upper = 0.0;
            this.difference = Number.MAX_VALUE;
            break;

          case NumberRange.Real:
            this.boundCAT = BoundType.Within;
            this.lower = -Number.MAX_VALUE;
            this.upper = Number.MAX_VALUE;
            this.difference = Number.MAX_VALUE;
            break;

          case NumberRange.RatioPositive:
            this.boundCAT = BoundType.Lower;
            this.lower = 1.0;
            this.upper = Number.MAX_VALUE;
            this.difference = Number.MAX_VALUE;
            break;
          case NumberRange.RatioNegative:
            this.boundCAT = BoundType.Within;
            this.lower = 0.0;
            this.upper = 1.0;
            this.difference = 1.0;
            break;
          case NumberRange.SelectedIndex:
            this.boundCAT = BoundType.Within;
            this.lower = -1.0;
            this.upper = Number.MAX_VALUE;
            this.difference = Number.MAX_VALUE;
            break;

          case NumberRange.FullCircle:
            this.boundCAT = BoundType.Within;
            this.lower = -360.0;
            this.upper = 360.0;
            this.difference = 720.0;
            break;
          case NumberRange.Polygon:
            this.boundCAT = BoundType.Lower;
            this.lower = 3.0;
            this.upper = Number.MAX_VALUE;
            this.difference = Number.MAX_VALUE;
            break;

          case NumberRange.Efficiency:
            this.boundCAT = BoundType.Within;
            this.lower = 0.0;
            this.upper = 100.0;
            this.difference = 100.0;
            break;
          case NumberRange.TemperatureC:
            this.boundCAT = BoundType.Lower;
            this.lower = -273.15;
            this.upper = Number.MAX_VALUE;
            this.difference = Number.MAX_VALUE;
            break;
          case NumberRange.Latitude:
            this.boundCAT = BoundType.Within;
            this.lower = -90.0;
            this.upper = 90.0;
            this.difference = 180.0;
            break;
          case NumberRange.Longitude:
          case NumberRange.Azimuth:
            this.boundCAT = BoundType.Within;
            this.lower = -180.0;
            this.upper = 180.0;
            this.difference = 360.0;
            break;
          case NumberRange.TimeZone:
            this.boundCAT = BoundType.Within;
            this.lower = -12.0;
            this.upper = 12.0;
            this.difference = 24.0;
            break;
          case NumberRange.Tilt:
            this.boundCAT = BoundType.Within;
            this.lower = 0.0;
            this.upper = 90.0;
            this.difference = 90.0;
            break;
          default:
            this.boundCAT = BoundType.Within;
            this.lower = -Number.MAX_VALUE;
            this.upper = Number.MAX_VALUE;
            this.difference = Number.MAX_VALUE;
            break;
        }
      }
    } else {
      if (numberCAT === undefined && values.length >= 0) {
        this.boundCAT = boundCAT;
        const sortedArray: number[] = values.sort();
        this.lower = sortedArray[0];
        this.upper = sortedArray[sortedArray.length - 1];
        this.difference = this.upper - this.lower;
      } else {
        this.boundCAT = boundCAT;
        this.lower = -Number.MAX_VALUE;
        this.upper = Number.MAX_VALUE;
        this.difference = Number.MAX_VALUE;
      }
    }
  }

  isCompliant(text: string): Numerical {
    const input: string = text.trim();
    if (input.length === 0) {
      return new Numerical(undefined, " must not be empty.");
    } else {
      const value: number = +text;
      if (this.checkType) {
        if (isNaN(value)) {
          return new Numerical(undefined, " must be a real base-10 number.");
        } else if (this.isOutOfRange(value)) {
          return new Numerical(undefined, this.errorMessage());
        } else {
          return new Numerical(value, undefined);
        }
      } else {
        if (input.includes(",") || input.includes(".") || isNaN(value)) {
          return new Numerical(undefined, " must be an integer.");
        } else if (this.isOutOfRange(value)) {
          return new Numerical(undefined, this.errorMessage());
        } else {
          return new Numerical(value, undefined);
        }
      }
    }
  }

  areCompliant(...values: string[]): { [key: string]: Numerical } {
    const output: { [key: string]: Numerical } = {};
    if (this.checkType) {
      values
        .map((x: string) => {
          return x.trim();
        })
        .forEach((x: string) => {
          const value: number = +x;
          if (isNaN(value)) {
            output[x] = new Numerical(undefined, " must be a real base-10 number.");
          } else if (this.isOutOfRange(value)) {
            output[x] = new Numerical(undefined, this.errorMessage());
          } else {
            output[x] = new Numerical(value, undefined);
          }
        });
    } else {
      values
        .map((x: string) => {
          return x.trim();
        })
        .forEach((x: string) => {
          const value: number = +x;
          if (x.includes(",") || x.includes(".") || isNaN(value)) {
            output[x] = new Numerical(undefined, " must be an integer.");
          } else if (this.isOutOfRange(value)) {
            output[x] = new Numerical(undefined, this.errorMessage());
          } else {
            output[x] = new Numerical(value, undefined);
          }
        });
    }
    return output;
  }

  reboundLower(limit: number) {
    this.lower = limit < this.lower ? limit : this.lower;
  }

  reboundUpper(limit: number) {
    this.upper = limit > this.upper ? limit : this.upper;
  }

  isOutOfRange(value: number): boolean {
    switch (this.boundCAT) {
      case BoundType.Lower:
        return value < this.lower;
      case BoundType.LowerEx:
        return value <= this.lower;

      case BoundType.Upper:
        return value > this.upper;
      case BoundType.UpperEx:
        return value >= this.upper;

      case BoundType.Within:
        return value < this.lower || value > this.upper;
      case BoundType.WithinEx:
        return value < this.lower || value >= this.upper;
      case BoundType.ExWithin:
        return value <= this.lower || value > this.upper;
      case BoundType.ExWithinEx:
        return value <= this.lower || value >= this.upper;

      case BoundType.Outside:
        return value >= this.lower && value <= this.upper;
      case BoundType.OutsideIn:
        return value >= this.lower && value < this.upper;
      case BoundType.InOutside:
        return value > this.lower && value <= this.upper;
      case BoundType.InOutsideIn:
        return value > this.lower && value < this.upper;

      default:
        return false;
    }
  }

  isWithinRange(value: number): boolean {
    switch (this.boundCAT) {
      case BoundType.Lower:
        return value >= this.lower;
      case BoundType.LowerEx:
        return value > this.lower;

      case BoundType.Upper:
        return value <= this.upper;
      case BoundType.UpperEx:
        return value < this.upper;

      case BoundType.Within:
        return value >= this.lower && value <= this.upper;
      case BoundType.WithinEx:
        return value >= this.lower && value < this.upper;
      case BoundType.ExWithin:
        return value > this.lower && value <= this.upper;
      case BoundType.ExWithinEx:
        return value > this.lower && value < this.upper;

      case BoundType.Outside:
        return value < this.lower || value > this.upper;
      case BoundType.OutsideIn:
        return value < this.lower || value >= this.upper;
      case BoundType.InOutside:
        return value <= this.lower || value > this.upper;
      case BoundType.InOutsideIn:
        return value <= this.lower || value >= this.upper;

      default:
        return false;
    }
  }

  isAnyWithinRange(...values: number[]): boolean {
    switch (this.boundCAT) {
      case BoundType.Lower:
        return values.some((x: number) => {
          x >= this.lower;
        });
      case BoundType.LowerEx:
        return values.some((x: number) => {
          x > this.lower;
        });

      case BoundType.Upper:
        return values.some((x: number) => {
          x <= this.upper;
        });
      case BoundType.UpperEx:
        return values.some((x: number) => {
          x < this.upper;
        });

      case BoundType.Within:
        return values.some((x: number) => {
          x >= this.lower && x <= this.upper;
        });
      case BoundType.WithinEx:
        return values.some((x: number) => {
          x >= this.lower && x < this.upper;
        });
      case BoundType.ExWithin:
        return values.some((x: number) => {
          x > this.lower && x <= this.upper;
        });
      case BoundType.ExWithinEx:
        return values.some((x: number) => {
          x > this.lower && x < this.upper;
        });

      case BoundType.Outside:
        return values.some((x: number) => {
          x < this.lower || x > this.upper;
        });
      case BoundType.OutsideIn:
        return values.some((x: number) => {
          x < this.lower || x >= this.upper;
        });
      case BoundType.InOutside:
        return values.some((x: number) => {
          x <= this.lower || x > this.upper;
        });
      case BoundType.InOutsideIn:
        return values.some((x: number) => {
          x <= this.lower || x >= this.upper;
        });

      default:
        return false;
    }
  }

  coerce(value: number): number {
    switch (this.boundCAT) {
      case BoundType.Lower:
        return value >= this.lower ? value : this.lower;
      case BoundType.LowerEx:
        return value > this.lower ? value : this.lower + Number.EPSILON;

      case BoundType.Upper:
        return value <= this.upper ? value : this.upper;
      case BoundType.UpperEx:
        return value < this.upper ? value : this.upper - Number.EPSILON;

      case BoundType.Within:
        return value < this.lower ? this.lower : value > this.upper ? this.upper : value;
      case BoundType.WithinEx:
        return value < this.lower ? this.lower : value >= this.upper ? this.upper - Number.EPSILON : value;
      case BoundType.ExWithin:
        return value <= this.lower ? this.lower + Number.EPSILON : value > this.upper ? this.upper : value;
      case BoundType.ExWithinEx:
        return value <= this.lower ? this.lower + Number.EPSILON : value >= this.upper ? this.upper - Number.EPSILON : value;

      case BoundType.Outside:
        return value < this.lower || value > this.upper ? value : value - this.lower < this.difference / 2.0 ? this.lower - Number.EPSILON : this.upper + Number.EPSILON;
      case BoundType.OutsideIn:
        return value < this.lower || value >= this.upper ? value : value - this.lower < this.difference / 2.0 ? this.lower - Number.EPSILON : this.upper;
      case BoundType.InOutside:
        return value <= this.lower || value > this.upper ? value : value - this.lower < this.difference / 2.0 ? this.lower : this.upper + Number.EPSILON;
      case BoundType.InOutsideIn:
        return value <= this.lower || value >= this.upper ? value : value - this.lower < this.difference / 2.0 ? this.lower : this.upper;

      default:
        return value;
    }
  }

  errorMessage(): string {
    switch (this.boundCAT) {
      case BoundType.Lower:
        return " must be greater than or equal to " + this.lower.toString() + ".";
      case BoundType.LowerEx:
        return " must be greater than " + this.lower.toString() + ".";

      case BoundType.Upper:
        return " must be less than or equal to " + this.upper.toString() + ".";
      case BoundType.UpperEx:
        return " must be less than " + this.upper.toString() + ".";

      case BoundType.Within:
        return " must be greater than or equal to " + this.lower.toString() + ", and less than or equal to " + this.upper.toString() + ".";
      case BoundType.WithinEx:
        return " must be greater than or equal to " + this.lower.toString() + ", and less than " + this.upper.toString() + ".";
      case BoundType.ExWithin:
        return " must be greater than " + this.lower.toString() + ", and less than or equal to " + this.upper.toString() + ".";
      case BoundType.ExWithinEx:
        return " must be greater than " + this.lower.toString() + ", and less than " + this.upper.toString() + ".";

      case BoundType.Outside:
        return " must be less than " + this.lower.toString() + ", or greater than " + this.upper.toString() + ".";
      case BoundType.OutsideIn:
        return " must be less than " + this.lower.toString() + ", or greater than or equal to " + this.upper.toString() + ".";
      case BoundType.InOutside:
        return " must be less than or equal to " + this.lower.toString() + ", or greater than " + this.upper.toString() + ".";
      case BoundType.InOutsideIn:
        return " must be less than or equal to " + this.lower.toString() + ", or greater than or equal to " + this.upper.toString() + ".";

      default:
        return "";
    }
  }
}

export class Numerical {
  value: number;
  message: string;
  available: boolean;

  constructor(value?: number, message?: string) {
    this.value = value ?? Number.NaN;
    this.message = message ?? "";
    this.available = !Number.isNaN(this.value) || this.message.length === 0;
  }
}
