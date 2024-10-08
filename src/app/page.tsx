//
//  page.tsx
//  ITAP-2004
//  SS Helping out Clive's group.
//
//  Created by Kevin Veragoo on 06/09/24.
//

'use client';
import { useEffect, useState } from 'react';
import { ProfileChart } from '../components/ProfileChart';
import Gauges from '../components/Gauges';
import EnergyFlow from '../components/EnergyFlow';
import SideBar from '../components/SideBar';
import { useGlobalContext } from '../context_store/global_context';
import resolveConfig from 'tailwindcss/resolveConfig';
import tailwindConfig from '../../tailwind.config';
import initialiserResult from '../data/initialise.json';
import { Ordbocker2DB, Ordbocker4DB } from './api_framework/OrdbockerxStructure';
import sampleResult from '../data/sample.json';
import { BASE_URL, DEMO, TIMESTEPSPEED } from '@/lib/global_constants';
import InfoCards from '@/components/InfoCards';

const fullConfig = resolveConfig(tailwindConfig);

export default function Home() {
  // Color theme.
  const { darkMode, setDarkMode } = useGlobalContext();
  useEffect(() => {
    if (darkMode) document.querySelector('html')?.classList.add('dark');
    else document.querySelector('html')?.classList.remove('dark');
  }, [darkMode]);

  // Handle input.
  const { timeFrame, setTimeFrame } = useGlobalContext();
  const { result, setResult } = useGlobalContext();
  const { batteryCost, batteryEnergy, electricalCost, buildingType, batteryLife } = useGlobalContext();

  const [debouncedBatteryCost, setDebouncedBatteryCost] = useState(10);
  useEffect(() => {
    const delayInputTimeoutId = setTimeout(() => {
      setDebouncedBatteryCost(batteryCost);
    }, 500);
    return () => clearTimeout(delayInputTimeoutId);
  }, [batteryCost]);

  const [debouncedBatteryEnergy, setDebouncedBatteryEnergy] = useState(10);
  useEffect(() => {
    const delayInputTimeoutId = setTimeout(() => {
      setDebouncedBatteryEnergy(batteryEnergy);
    }, 500);
    return () => clearTimeout(delayInputTimeoutId);
  }, [batteryEnergy]);

  const [debouncedElectricalCost, setDebouncedElectricalCost] = useState(0.3);
  useEffect(() => {
    const delayInputTimeoutId = setTimeout(() => {
      setDebouncedElectricalCost(electricalCost);
    }, 500);
    return () => clearTimeout(delayInputTimeoutId);
  }, [electricalCost]);

 const [debouncedBatteryLife, setDebouncedBatteryLife] = useState(10);
 useEffect(() => {
   const delayInputTimeoutId = setTimeout(() => {
     setDebouncedBatteryLife(batteryLife);
   }, 500);
   return () => clearTimeout(delayInputTimeoutId);
 }, [batteryLife]);

  useEffect(() => {
    if (DEMO) return setResult(JSON.parse(JSON.stringify(sampleResult)));
    
    (async () => {
      setResult(JSON.parse(JSON.stringify(initialiserResult)));
      setTimeFrame(0);
      const newInput: Ordbocker2DB = {
        profileId: buildingType === 'Residential' ? 'res' : 'ind',
        timestamp: new Date(),
        batteryEnergy: debouncedBatteryEnergy,
        batteryCost: debouncedBatteryCost,
        gridCost: debouncedElectricalCost,
        batteryLife: debouncedBatteryLife,
      };
      console.log(newInput);
      const newResult = await fetchResults(newInput);
      // console.log(newResult);
      if (newResult) setResult(newResult);
      else alert('There was an error with the API.');
    })();
    // console.log(debouncedElectricalCost);
  }, [debouncedBatteryCost, debouncedBatteryEnergy, debouncedElectricalCost, buildingType, setResult, setTimeFrame, debouncedBatteryLife]);

  // Timer functions.
  useEffect(() => {
    const interval = window.setInterval(() => {
      setTimeFrame((prev) => prev + 1);
    }, TIMESTEPSPEED);
    return () => {
      window.clearInterval(interval);
    };
  });

  useEffect(() => {
    if (timeFrame === result.timeseries.length - 1) setTimeFrame(0);
  }, [result.timeseries.length, setTimeFrame, timeFrame]);

  const fetchResults = async (data: Ordbocker2DB): Promise<Ordbocker4DB | undefined> => {
    try {
      const url: string = BASE_URL + '/api/compute';
      const response = await fetch(url, { method: 'POST', body: JSON.stringify(data) });
      const responseJSON = await response.json();
      if (response.ok) return responseJSON.data as Ordbocker4DB;
      else throw new Error(`${response.status}`);
    } catch (error) {
      console.error(error);
    }
  };

  // useEffect(() => {
  //   console.log(fullConfig.theme.colors.gray[100]);
  //   // @ts-ignore
  //   console.log(fullConfig.theme.colors.accent[1]);
  //   console.log(customColorClass2Hex('--accent-1'));
  // }, []);

  return (
    <main className='flex h-screen bg-background'>
      <SideBar className='h-screen w-1/4 min-w-64 max-w-96'></SideBar>
      <div className='pl-4 pr-4 pt-4 pb-4 flex flex-col gap-y-4 h-screen w-full'>
        <div className='h-2/6 bg-card rounded-md shadow-lg'>
          <ProfileChart></ProfileChart>
        </div>
        <div className='h-1/6 bg-card rounded-md shadow-lg'>
          <Gauges></Gauges>
        </div>
        <div className='h-2/6 bg-card rounded-md overflow-clip shadow-lg'>
          <EnergyFlow></EnergyFlow>
        </div>
        <div className='h-1/6 bg-card rounded-md overflow-none shadow-lg'>
          <InfoCards></InfoCards>
        </div>
      </div>
    </main>
  );
}
