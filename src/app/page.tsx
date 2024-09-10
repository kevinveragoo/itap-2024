"use client"
import { useEffect } from 'react';
import Battery from './components/Battery';
import SideBar from './components/SideBar';
import { useGlobalContext } from './context_store/global_context';


export default function Home() {
  const { batteryEnergy, setBatteryEnergy } = useGlobalContext();
  const { darkMode, setDarkMode } = useGlobalContext();

  useEffect(() => {
    if (darkMode) document.querySelector("html")?.classList.add("dark");
    else document.querySelector('html')?.classList.remove('dark');
  },[darkMode])

  return (
    <main className='flex flex-col h-screen bg-itapGray-800'>
      <SideBar></SideBar>
      <div className='pl-[25rem] pr-4 pt-4 pb-4 flex flex-col gap-y-4 h-screen w-full'>
        <div className='basis-1/3 bg-itapGray-900 rounded-md'>Chart</div>
        <div className='basis-1/3 bg-itapGray-900 rounded-md'>Gauges</div>
        <div className='basis-1/3 bg-itapGray-900 rounded-md'>
          <Battery fromSOC={50} toSOC={batteryEnergy}></Battery>
        </div>
      </div>
    </main>
  );
}
