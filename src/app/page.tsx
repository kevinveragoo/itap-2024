import Image from "next/image";
import Battery from "./components/battery/Battery";

export default function Home() {
  return (
    <main className="flex min-h-screen flex-col items-center justify-between p-24 bg-black">
      <Battery></Battery>
    </main>
  );
}
