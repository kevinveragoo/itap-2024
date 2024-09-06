import Battery from "./components/battery/Battery";

export default function Home() {
  return (
    <main className='h-screen bg-black'>
      <div className='h-full grid md:grid-cols-4'>
        <div className='md:col-span-1 flex bg-yellow-200'>
          <div className='rounded-xl border-4 border-cyan-500 m-auto'>
            <div className='grid grid-rows-3 gap-4 p-4'>
              <div>No of Batteries:</div>
              <div>Cost per Battery:</div>
              <div>Electricity Cost:</div>
            </div>
          </div>
        </div>
        <div className='md:col-span-3 w-full h-full bg-yellow-100'>
          <Battery></Battery>
        </div>
      </div>
    </main>
  );
}
