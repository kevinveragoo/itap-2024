//
//  context_store/global-context.tsx
//  ITAP-2004
//  SS Helping out Clive's group.
//
//  Created by Kevin Veragoo on 06/09/24.
//

'use client';
import { time } from 'console';
import { createContext, useContext, Dispatch, SetStateAction, useState } from 'react';
import { Ordbocker4DB } from '../app/api_framework/OrdbockerxStructure';
import initialiserResult from '../data/initialise.json';
import { BUILDING_TYPES } from '@/lib/global_constants';

// A global Context for the front-end.

type GlobalContextProps = {
  darkMode: boolean;
  setDarkMode: Dispatch<SetStateAction<boolean>>;

  batteryCost: number;
  setBatteryCost: Dispatch<SetStateAction<number>>;

  batteryEnergy: number;
  setBatteryEnergy: Dispatch<SetStateAction<number>>;

  electricalCost: number;
  setElectricalCost: Dispatch<SetStateAction<number>>;

  buildingType: string;
  setBuildingType: Dispatch<SetStateAction<string>>;

  batteryLife: number;
  setBatteryLife: Dispatch<SetStateAction<number>>;

  result: Ordbocker4DB;
  setResult: Dispatch<SetStateAction<Ordbocker4DB>>;

  timeFrame: number;
  setTimeFrame: Dispatch<SetStateAction<number>>;
};

const GlobalContext = createContext<GlobalContextProps | undefined>(undefined);

// GlobalContextProvider
type GlobalContextProviderProps = {
  children?: React.ReactNode;
};

export const GlobalContextProvider: React.FunctionComponent<GlobalContextProviderProps> = ({ children }) => {
  const [darkMode, setDarkMode] = useState(true);

  const [batteryCost, setBatteryCost] = useState(150);
  const [batteryEnergy, setBatteryEnergy] = useState(1);
  const [electricalCost, setElectricalCost] = useState(0.3);
  const [buildingType, setBuildingType] = useState(BUILDING_TYPES.length > 0 ? BUILDING_TYPES[0] : "");
  const [batteryLife, setBatteryLife] = useState(10);

  const [result, setResult] = useState<Ordbocker4DB>(JSON.parse(JSON.stringify(initialiserResult)));
  const [timeFrame, setTimeFrame] = useState(0);
  return (
    <GlobalContext.Provider
      value={{
        darkMode: darkMode,
        setDarkMode: setDarkMode,

        batteryCost: batteryCost,
        setBatteryCost: setBatteryCost,

        batteryEnergy: batteryEnergy,
        setBatteryEnergy: setBatteryEnergy,

        electricalCost: electricalCost,
        setElectricalCost: setElectricalCost,

        buildingType: buildingType,
        setBuildingType: setBuildingType,

        batteryLife: batteryLife,
        setBatteryLife: setBatteryLife,

        result: result,
        setResult: setResult,

        timeFrame: timeFrame,
        setTimeFrame: setTimeFrame,
      }}>
      {children}
    </GlobalContext.Provider>
  );
};

// Custom Hook
export const useGlobalContext = () => {
  const globalContext = useContext(GlobalContext);

  if (globalContext === undefined) {
    throw new Error('useGlobalContext must be used with a GlobalContextProps.');
  }

  return globalContext;
};
