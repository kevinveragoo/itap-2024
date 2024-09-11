import React from "react";
import { useGlobalContext } from "../context_store/global_context";
import Battery from "./Battery";

type GraphicProps = {

};

const Graphic: React.FunctionComponent<GraphicProps> = (props) => {
  const { batteryEnergy, setBatteryEnergy } = useGlobalContext();

    return (
      <div className='grid grid-cols-8 gap-1 items-stretch h-full'>
        <div className=' bg-yellow-200'></div>
        <div className='row-span-3 bg-yellow-200'></div>
        <div className=' bg-yellow-200'></div>
        <div className=' bg-yellow-200'></div>
        <div className='row-span-3 bg-yellow-200'></div>
        <div className=' bg-yellow-200'></div>
        <div className=' bg-yellow-200'></div>
        <div className=' bg-yellow-200'></div>
        <div className=' bg-yellow-200'></div>
        <div className=' bg-yellow-200'></div>
        <div className=' bg-yellow-200'></div>
        <div className=' bg-yellow-200'></div>
        <div className='flex my-auto col-span-2 row-span-11'>
          <Battery fromSOC={50} toSOC={batteryEnergy}></Battery>
        </div>
        <div className=' bg-yellow-200'></div>
        <div className=' bg-yellow-200'></div>
        <div className=' bg-yellow-200'></div>
        <div className=' bg-yellow-200'></div>
        <div className=' bg-yellow-200'></div>
        <div className='row-span-3 bg-yellow-200'>
          <div className='flex mx-auto h-full w-4 bg-cyan-500'></div>
        </div>
        <div className=' bg-yellow-200'></div>
        <div className=' bg-yellow-200'></div>
        <div className='row-span-3 bg-yellow-200'></div>
        <div className=' bg-yellow-200'></div>
        <div className=' bg-yellow-200'></div>
        <div className=' bg-yellow-200'></div>
        <div className=' bg-yellow-200'></div>
        <div className=' bg-yellow-200'></div>
        <div className=' bg-yellow-200'></div>
        <div className=' bg-yellow-200'></div>
        <div className=' bg-yellow-200'></div>
        <div className=' bg-yellow-200'></div>
        <div className='col-span-6 bg-yellow-200'>
          <div className='flex mx-auto justify-center h-full w-5/6 bg-cyan-500'></div>
        </div>
        <div className=' bg-yellow-200'></div>
        <div className='row-span-3 bg-yellow-200'>
          <div className='flex mx-auto h-full w-4 bg-cyan-500'></div>
        </div>
        <div className=' bg-yellow-200'></div>
        <div className='row-span-3 bg-yellow-200'></div>
        <div className=' bg-yellow-200'></div>
        <div className=' bg-yellow-200'></div>
        <div className=' bg-yellow-200'></div>
        <div className=' bg-yellow-200'></div>
        <div className=' bg-yellow-200'></div>
        <div className=' bg-yellow-200'></div>
        <div className=' bg-yellow-200'></div>
        <div className=' bg-yellow-200'></div>
        <div className=' bg-yellow-200'></div>
        <div className=' bg-yellow-200'></div>
        <div className=' bg-yellow-200'></div>
        <div className='row-span-3 bg-yellow-200'></div>
        <div className=' bg-yellow-200'></div>
        <div className='col-span-3 bg-yellow-200'></div>
        <div className=' bg-yellow-200'></div>
        <div className=' bg-yellow-200'></div>
        <div className=' bg-yellow-200'></div>
        <div className=' bg-yellow-200'></div>
        <div className=' bg-yellow-200'></div>
        <div className=' bg-yellow-200'></div>
        <div className=' bg-yellow-200'></div>
        <div className=' bg-yellow-200'></div>
        <div className=' bg-yellow-200'></div>
        <div className=' bg-yellow-200'></div>
        <div className=' bg-yellow-200'></div>
        <div className=' bg-yellow-200'></div>
      </div>
    );
}

export default React.memo( Graphic );