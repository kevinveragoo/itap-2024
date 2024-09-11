import React from 'react';
import { Chart as ChartJS, CategoryScale, LinearScale, PointElement, LineElement, Title, Tooltip, Legend } from 'chart.js';
import { Line } from 'react-chartjs-2';
import { useGlobalContext } from '@/context_store/global_context';

ChartJS.register(CategoryScale, LinearScale, PointElement, LineElement, Title, Tooltip, Legend);

export const options = {
  responsive: true,

  interaction: {
    mode: 'index' as const,
    intersect: false,
  },
  stacked: false,
  plugins: {
    title: {
      display: true,
      text: 'Line Chart',
    },
    legend: {
      position: 'bottom' as const,
    },
  },
  scales: {
    y: {
      type: 'linear' as const,
      display: true,
      position: 'left' as const,
    },
  },
};

export function Chart() {
  const { result, setResult } = useGlobalContext();

  // const labels = ['00', '01', '02', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '16', '17', '18', '19', '20', '21', '22', '23'];
  const labels = result.timeseries.map((entry) => new Date(entry.timestamp).getHours());

  const data = {
    labels,
    datasets: [
      {
        label: 'Solar Profile',
        // data: Array.from(Array(24).keys()),
        data: result.timeseries.map(entry => entry.solarPower),
        borderColor: '#facc15',
        backgroundColor: '#7c2d12',
        yAxisID: 'y',
      },
      {
        label: 'Building Load',
        // data: Array.from(Array(24).keys()).reverse(),
        data: result.timeseries.map(entry => entry.loadDemand),
        borderColor: '#ef4444',
        backgroundColor: '#ffffff',
        yAxisID: 'y',
      },
    ],
  };

  return <Line className='flex mx-auto h-full' options={options} data={data} />;
}
