"use client"
import Battery from './components/Battery';
import SideBar from './components/SideBar';
import { useGlobalContext } from './context_store/global_context';


export default function Home() {
  const { batteryEnergy, setBatteryEnergy } = useGlobalContext();

  return (
    <main className='flex flex-col h-screen bg-itapGray-900 dark'>
      <SideBar></SideBar>
      <div className='bg-yellow-100'>
        <Battery fromSOC={50} toSOC={batteryEnergy}></Battery>
      </div>
    </main>
  );
}
