export default function Loading() {
  return (
    <div style={{ padding: 4 }} aria-busy="true" aria-label="Loading">
      <div className="rbar" />
      <div className="sk" style={{ height: 22, width: '30%', marginBottom: 20 }} />
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit,minmax(200px,1fr))', gap: 14 }}>
        {[0, 1, 2, 3].map((i) => <div key={i} className="sk" style={{ height: 110, animationDelay: `${i * 0.12}s` }} />)}
      </div>
      <div className="sk" style={{ height: 220, marginTop: 14 }} />
    </div>
  );
}
