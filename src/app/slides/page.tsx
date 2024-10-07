'use client';
import { useGlobalContext } from '@/context_store/global_context';
import Link from 'next/link';
import React from 'react';

type SlidesProps = {};

const Slides: React.FunctionComponent<SlidesProps> = (props) => {
  const { darkMode, setDarkMode } = useGlobalContext();

  return (
    <main className='flex flex-col h-screen bg-background'>
      <div className='flex h-full mx-auto'>
        <video controls loop autoPlay>
          <source src='IHPC_Intro-Presentation_V2.mp4' type='video/mp4' />
          Your browser does not support the video tag.
        </video>
      </div>

      <div className=' h-10 bg-accent-2'>
        <Link href={`/`}>
                  <div className='w-full h-full text-foreground'>{`<- Demo`}</div>
        </Link>
      </div>
    </main>
  );
};

export default React.memo(Slides);
