'use client';
import { useEffect } from 'react';
import { Chart } from '../components/Chart';
import Gauges from '../components/Gauges';
import Graphic from '../components/Graphic';
import SideBar from '../components/SideBar';
import { useGlobalContext } from '../context_store/global_context';

export default function Home() {
  const { darkMode, setDarkMode } = useGlobalContext();

  useEffect(() => {
    if (darkMode) document.querySelector('html')?.classList.add('dark');
    else document.querySelector('html')?.classList.remove('dark');
  }, [darkMode]);

  return (
    <main className='flex flex-col h-screen bg-itapGray-800'>
      <SideBar></SideBar>
      <div className='pl-[25rem] pr-4 pt-4 pb-4 flex flex-col gap-y-4 h-screen w-full'>
        <div className='h-1/2 bg-itapGray-900 rounded-md'>
          <Chart></Chart>
        </div>
        <div className='bg-itapGray-900 rounded-md'>
          <Gauges></Gauges>
        </div>
        <div className='h-full bg-itapGray-900 rounded-md'>
          <Graphic></Graphic>
        </div>
      </div>
    </main>
  );
}
