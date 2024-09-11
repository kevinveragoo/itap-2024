//
//  context_store/global-context.tsx
//  GPAT (Grid Planning and Analytics Tool)
//  An IHPC, EMA (Energy Markey Authority) project, funded by the "Public Sector Translational (TRANS) Research and Development Top-Up Grant, NRF".
//
//  Created by Kevin Veragoo on 15/09/23.
//

'use client';
import { createContext, useContext, Dispatch, SetStateAction, useState } from 'react';
import { Ordbocker4DB } from '../app/api_framework/OrdbockerxStructure';
import sampleResult from '../data/sample.json';

// A global Context for the front-end.

type GlobalContextProps = {
  batteryCost: number;
  setBatteryCost: Dispatch<SetStateAction<number>>;

  batteryEnergy: number;
  setBatteryEnergy: Dispatch<SetStateAction<number>>;

  electricalCost: number;
  setElectricalCost: Dispatch<SetStateAction<number>>;

  darkMode: boolean;
  setDarkMode: Dispatch<SetStateAction<boolean>>;

  result: Ordbocker4DB;
  setResult: Dispatch<SetStateAction<Ordbocker4DB>>;
};

const GlobalContext = createContext<GlobalContextProps | undefined>(undefined);

// GlobalContextProvider
// Keep it in this file, rather than top level, such as layout.tsx file because it requires "use client" for useState.
type GlobalContextProviderProps = {
  children?: React.ReactNode;
};

export const GlobalContextProvider: React.FunctionComponent<GlobalContextProviderProps> = ({ children }) => {
  const [batteryCost, setBatteryCost] = useState(10);
  const [batteryEnergy, setBatteryEnergy] = useState(10);
  const [electricalCost, setElectricalCost] = useState(10);
  const [darkMode, setDarkMode] = useState(true);
  const [result, setResult] = useState<Ordbocker4DB>(JSON.parse(JSON.stringify(sampleResult)));

  return (
    <GlobalContext.Provider
      value={{
        batteryCost: batteryCost,
        setBatteryCost: setBatteryCost,

        batteryEnergy: batteryEnergy,
        setBatteryEnergy: setBatteryEnergy,

        electricalCost: electricalCost,
        setElectricalCost: setElectricalCost,

        darkMode: darkMode,
        setDarkMode: setDarkMode,

        result: result,
        setResult: setResult,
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
