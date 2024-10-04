'use client';
import { Slider } from '@/components/ui/slider';
import React from 'react';
import { useGlobalContext } from '../context_store/global_context';
import { Label } from '@/components/ui/label';
import { RadioGroup, RadioGroupItem } from '@/components/ui/radio-group';
import { BUILDING_TYPES } from '@/lib/global_constants';
import Image from 'next/image';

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
        <span className='text-xl'>{props.value.toString()}</span>
        <span>{` ${props.unit}`}</span>
      </div>
      <div className='text-md'>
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
    <div className='sidebar-icon flex flex-col gap-y-2'>
      <RadioGroup
        defaultValue={BUILDING_TYPES[0]}
        value={props.value}
        onValueChange={(newValue) => {
          props.setValue(newValue);
        }}>
        {BUILDING_TYPES.map((buildingType, index) => (
          <div key={buildingType} className='flex items-center space-x-2'>
            <RadioGroupItem value={BUILDING_TYPES[index]} id='option-one' />
            <Label htmlFor={BUILDING_TYPES[index]}>
              <div className='text-md'>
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
        {darkMode && <Image width={200} height={50} src='/ASTAR_BC_Horizontal_Logo__White_RGB.png' alt='ASTAR Battery Centre Logo' />}
        {!darkMode && <Image width={200} height={50} src='/ASTAR_BC_Horizontal_Logo__BW_RGB.png' alt='ASTAR Battery Centre Logo' />}
      </div>
      <div className='flex flex-col gap-y-10 my-auto overflow-y-scroll'>
        <SideBarRadioGroup value={buildingType} setValue={setBuildingType}></SideBarRadioGroup>
        <SideBarSliderItem value={batteryEnergy} unit='MWh' setValue={setBatteryEnergy} minValue={1} maxValue={10} stepValue={1}>
          Total Battery Energy
        </SideBarSliderItem>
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
