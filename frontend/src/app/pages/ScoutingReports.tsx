export function ScoutingReports() {
  return (
    <section className="mx-auto max-w-5xl">
      <p className="text-xs font-bold uppercase tracking-[0.2em] text-[#21C76A]">Scouting Reports</p>
      <h1 className="mt-2 text-3xl font-bold">Scouting Reports</h1>
      <div className="mt-6 grid gap-4 sm:grid-cols-2">
        <div className="rounded-2xl border border-[#2C313A] bg-[#141C27] p-6">
          <p className="text-sm text-[#A7ABB6]">Player assessments and scouting conclusions</p>
          <p className="mt-5 font-mono text-3xl font-bold">0</p>
        </div>
        <div className="rounded-2xl border border-dashed border-[#2C313A] bg-[#141C27] p-6">
          <p className="text-sm font-bold">No live records yet</p>
          <p className="mt-2 text-sm text-[#A7ABB6]">Data will appear as the organisation begins this activity.</p>
        </div>
      </div>
    </section>
  )
}
