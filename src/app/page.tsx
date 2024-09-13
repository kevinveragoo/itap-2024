//
//  page.tsx
//  ITAP-2004
//  SS Helping out Clive's group.
//
//  Created by Kevin Veragoo on 06/09/24.
//

'use client';
import { useEffect, useRef } from 'react';
import { Chart } from '../components/Chart';
import Gauges from '../components/Gauges';
import Graphic from '../components/Graphic';
import SideBar from '../components/SideBar';
import { useGlobalContext } from '../context_store/global_context';
import resolveConfig from 'tailwindcss/resolveConfig';
import tailwindConfig from '../../tailwind.config';

const fullConfig = resolveConfig(tailwindConfig);

export default function Home() {
  const { darkMode, setDarkMode } = useGlobalContext();
  const { timeFrame, setTimeFrame } = useGlobalContext();
  const { result, setResult } = useGlobalContext();

  useEffect(() => {
    if (darkMode) document.querySelector('html')?.classList.add('dark');
    else document.querySelector('html')?.classList.remove('dark');
  }, [darkMode]);

  useEffect(() => {
    console.log(fullConfig.theme.colors.gray[100]);
    // @ts-ignore
    console.log(fullConfig.theme.colors.itapGray[100]);
  }, []);

  useEffect(() => {
    const interval = window.setInterval(() => {
      setTimeFrame((prev) => prev + 1);
    }, 2000);
    return () => {
      window.clearInterval(interval);
    };
  }, []);

  useEffect(() => {
    console.log(timeFrame)
    if (timeFrame === result.timeseries.length-1) setTimeFrame(0);
  }, [timeFrame]);

  return (
    <main className='flex h-screen bg-itapGray-800'>
      <SideBar className='h-screen w-1/4 min-w-64 max-w-96'></SideBar>
      <div className='pl-4 pr-4 pt-4 pb-4 flex flex-col gap-y-4 h-screen w-full'>
        <div className='h-2/6 bg-itapGray-900 rounded-md'>
          <Chart></Chart>
        </div>
        <div className='h-1/6 bg-itapGray-900 rounded-md'>
          <Gauges></Gauges>
        </div>
        <div className='h-3/6 bg-itapGray-900 rounded-md'>
          <Graphic></Graphic>
        </div>
      </div>
    </main>
  );
}
