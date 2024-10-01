'use client';
import { Slider } from '@/components/ui/slider';
import React from 'react';
import { useGlobalContext } from '../context_store/global_context';
import { Label } from '@/components/ui/label';
import { RadioGroup, RadioGroupItem } from '@/components/ui/radio-group';
import { BUILDING_TYPES } from '@/lib/global_constants';

const ASTARIcon = (props: { fillColor: string; className: string }) => (
  <svg xmlns='http://www.w3.org/2000/svg' width={765.333} height={556} fill={props.fillColor} viewBox='0 0 574 417' {...props}>
    <path d='M485.9 29.6c-1.6 1.9-21 46.6-20.5 47.2.3.2 2.6-.2 5.2-1 5.2-1.5 5.3-1.6 10.6-13.3l3.2-7 .7 4c.4 2.2.8 5.7.8 7.7.1 2 .5 3.9.9 4.2 1.6 1 8.2-1.7 8.2-3.3 0-.9-.9-9.6-2-19.4-2.1-19.7-3.5-23.4-7.1-19.1zM476.1 85c-30.4 7.6-55.8 14.3-56.3 14.8s-.8 2-.6 3.3c.3 2.2 1.2 2.6 11.3 4.5 15 2.8 16.2 3.1 16.9 5.1.4 1-3.5 11.4-10.5 27.5-9.3 21.4-11 26-9.9 27.3.7.8 1.8 1.5 2.5 1.5 1.4 0 103-88.8 105.3-92 1.5-2.1.1-6.1-2.1-5.9-.7.1-26.1 6.3-56.6 13.9zM260 115.1c-20.7 2.4-42.7 9-60.5 18.2-37.2 19.5-73.5 46.6-107.1 80.2-25.3 25.2-38.2 42.4-49.5 66-7.8 16.3-10.2 25.2-10.3 38.5-.1 11.7 1.3 18.8 5.4 27 10.9 21.8 33.2 37.7 58.9 42 18.7 3.1 40.7-4.2 63.5-21.1 18.7-13.9 54.4-50.4 72.3-73.9 3.7-4.9 6.9-8.8 7-8.6.2.1-.2 3.8-.7 8.2-1.6 12.1-1.3 38.5.5 48.9 2.2 12.8 7.8 23.8 17 33.1 11.5 11.7 24.2 15.9 40.7 13.6 34.2-4.6 70.3-31 115.7-84.6 22.2-26.1 35.1-44.6 42-59.8 5.5-12 6.1-18 2.1-19.3-3.1-1-5.2.8-17.1 14.6-23.1 27-58.6 61.6-81 79.1-12 9.4-30.8 21.9-39.1 26.1-10.4 5.2-17.5 3.8-22.3-4.4-1.8-3-2-5.1-1.9-18.9.1-18.2 1.9-28.3 8.7-48.5 14.9-44.3 32.4-74.8 60.5-105.9 8.3-9.1 9.7-12.4 9.7-22.1 0-7-.4-8.7-3-13.4-5.8-10.6-15.1-16.1-27-16.1-8.1 0-15 3.4-21 10.5l-4.6 5.3-6.4-4.3c-14.3-9.7-30.6-12.9-52.5-10.4zm35.8 38.7c2.1.6-.9 4.4-32.8 42.2-58.2 68.6-76.8 89-111.7 122.5-21.5 20.5-33 29.7-44.7 35.5-11.3 5.7-15.3 5.4-18.9-1.4-1.9-3.5-2.2-5.7-2.2-15.6 0-9.5.4-12.7 2.4-18.5 9.3-27 30.4-58.9 57.8-87.5 36.8-38.4 87.4-70.3 121.3-76.5 7.8-1.4 24.8-1.8 28.8-.7zM496.1 125.4l-3.3 3.4.7 9.4.6 9.3-2.8-3.5c-1.5-1.9-3.8-4.6-5-6l-2.2-2.5-3.2 3.2c-2.4 2.3-3 3.5-2.2 4.5 9.1 11.9 21.8 27.1 23 27.5 3.8 1.5 4-1.8 1.7-23.9-1.3-11.7-2.3-22.1-2.3-23.1-.1-2.5-1.3-2.1-5 1.7z' />
  </svg>
);

// SideBarSliderItem
type SideBarSliderItemProps = {
  value: number;
  unit: string;
  minValue: number;
  maxValue: number;
  stepValue: number;
  setValue: (newValue: number) => void;
  children: React.ReactNode;
};

const SideBarSliderItem: React.FunctionComponent<SideBarSliderItemProps> = (props) => {
  return (
    <div className='sidebar-icon flex flex-col gap-y-4'>
      <div>
        <span className='text-4xl 2xl:text-6xl'>{props.value.toString()}</span>
        <span>{` ${props.unit}`}</span>
      </div>
      <div className='text-sm 2xl:text-xl'>
        <span>{props.children}</span>
      </div>

      <Slider
        defaultValue={[props.value]}
        max={props.maxValue}
        min={props.minValue}
        step={props.stepValue}
        onValueChange={(newValue) => {
          props.setValue(newValue[0]);
        }}></Slider>
    </div>
  );
};

// SideBarRadioGroupItem
type SideBarRadioGroupProps = {
  value: string;
  setValue: (newValue: string) => void;
};

const SideBarRadioGroup: React.FunctionComponent<SideBarRadioGroupProps> = (props) => {
  return (
    <div className='sidebar-icon flex flex-col gap-y-4'>
      <RadioGroup defaultValue={BUILDING_TYPES[0]} value={props.value} onValueChange={(newValue)=>{props.setValue(newValue)}}>
        {BUILDING_TYPES.map((buildingType, index) => (
          <div key={buildingType} className='flex items-center space-x-2'>
            <RadioGroupItem value={BUILDING_TYPES[index]} id='option-one' />
            <Label htmlFor={BUILDING_TYPES[index]}>
              <div className='text-sm 2xl:text-xl'>
                <span>{buildingType} Building</span>
              </div>
            </Label>
          </div>
        ))}
      </RadioGroup>
    </div>
  );
};

// Sidebar
type SideBarProps = {
  className?: string;
};

const SideBar: React.FunctionComponent<SideBarProps> = (props) => {
  const { darkMode, setDarkMode } = useGlobalContext();
  const { batteryCost, setBatteryCost } = useGlobalContext();
  const { batteryEnergy, setBatteryEnergy } = useGlobalContext();
  const { electricalCost, setElectricalCost } = useGlobalContext();
  const { batteryLife, setBatteryLife } = useGlobalContext();
  const { buildingType, setBuildingType } = useGlobalContext();

  return (
    <div className={props.className + '  top-0 left-0 flex flex-col bg-background text-foreground shadow-lg border-r-4 border-card'}>
      <div
        className='relative flex items-center p-4 w-6/6 mt-2 mb-2 mx-auto '
        onClick={() => {
          setDarkMode((prev) => !prev);
        }}>
        <ASTARIcon fillColor={darkMode ? '#ffffff' : '#000000'} className='w-24 h-24'></ASTARIcon>
        <div className='text-xs text-black dark:text-white'>
          <div>A*STAR</div>
          <div>Battery Center</div>
          <div className='flex w-full h-0.5 bg-foreground'></div>
          <div> A*BC</div>
        </div>
      </div>
      <div className='flex flex-col gap-y-10 my-auto overflow-y-scroll'>
        <SideBarRadioGroup value={buildingType} setValue={setBuildingType}></SideBarRadioGroup>
        <SideBarSliderItem value={batteryEnergy} unit='MWh' setValue={setBatteryEnergy} minValue={1} maxValue={10} stepValue={1}>
          Total Battery Energy
        </SideBarSliderItem>
        <p></p>
        <p></p>
        <SideBarSliderItem value={batteryLife} unit='years' setValue={setBatteryLife} minValue={3} maxValue={15} stepValue={1}>
          Battery Life
        </SideBarSliderItem>
        <SideBarSliderItem value={batteryCost} unit='$/kWh' setValue={setBatteryCost} minValue={50} maxValue={250} stepValue={10}>
          Battery Unit Cost
        </SideBarSliderItem>
        <SideBarSliderItem value={electricalCost} unit='$/kWh' setValue={setElectricalCost} minValue={0.1} maxValue={0.5} stepValue={0.1}>
          Grid Electricity Rate
        </SideBarSliderItem>
      </div>
    </div>
  );
};

export default React.memo(SideBar);
