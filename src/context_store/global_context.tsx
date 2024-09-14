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
// import initialiserResult from '../data/sample.json';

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

  result: Ordbocker4DB;
  setResult: Dispatch<SetStateAction<Ordbocker4DB>>;

  timeFrame: number;
  setTimeFrame: Dispatch<SetStateAction<number>>;
};

const GlobalContext = createContext<GlobalContextProps | undefined>(undefined);

// GlobalContextProvider
// Keep it in this file, rather than top level, such as layout.tsx file because it requires "use client" for useState.
type GlobalContextProviderProps = {
  children?: React.ReactNode;
};

export const GlobalContextProvider: React.FunctionComponent<GlobalContextProviderProps> = ({ children }) => {
  const [darkMode, setDarkMode] = useState(true);

  const [batteryCost, setBatteryCost] = useState(10);
  const [batteryEnergy, setBatteryEnergy] = useState(10);
  const [electricalCost, setElectricalCost] = useState(10);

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
