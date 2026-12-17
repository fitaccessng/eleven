import { Link } from 'react-router-dom'

export function PlayerDevelopment() {
  return (
    <section className="mx-auto max-w-5xl">
      <p className="text-xs font-bold uppercase tracking-[0.2em] text-[#21C76A]">Development centre</p>
      <h1 className="mt-2 text-3xl font-bold">Player Development</h1>
      <div className="mt-6 rounded-2xl border border-[#2C313A] bg-[#141C27] p-6">
        <p className="text-[#A7ABB6]">Select a player to assign training, view progression and track development history.</p>
        <Link to="/players" className="mt-5 inline-block rounded-lg bg-[#21C76A] px-4 py-2 text-sm font-bold text-[#00210C]">Choose a player</Link>
      </div>
    </section>
  )
}
