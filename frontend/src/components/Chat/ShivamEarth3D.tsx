/* CSS-built dimensional Arc Reactor. The parent supplies the live voice state. */
export function ShivamEarth3D() {
  return (
    <div className="shivam-arc-reactor" role="img" aria-label="SHIVAM त्रिमितीय Arc Reactor">
      <span className="arc-reactor-aura" />
      <span className="arc-reactor-halo arc-reactor-halo-back" />
      <span className="arc-reactor-coil arc-reactor-coil-outer" />
      <span className="arc-reactor-coil arc-reactor-coil-inner" />
      <span className="arc-reactor-bridge arc-reactor-bridge-horizontal" />
      <span className="arc-reactor-bridge arc-reactor-bridge-vertical" />
      <span className="arc-reactor-core-shell">
        <span className="arc-reactor-core">
          <span className="arc-reactor-core-light" />
          <span className="arc-reactor-core-mark">S</span>
        </span>
      </span>
      <span className="arc-reactor-halo arc-reactor-halo-front" />
      <span className="arc-reactor-energy arc-reactor-energy-one" />
      <span className="arc-reactor-energy arc-reactor-energy-two" />
      <span className="arc-reactor-caption">ARC CORE · SHIVAM</span>
    </div>
  );
}
