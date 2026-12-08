import { NavLink, Outlet, useMatch } from 'react-router-dom';
import '../styles/reportes.css';
import '@/shared/styles/tema-claro.css';
import '../styles/reportes-claro.css';

const secciones = [
  { ruta: 'estaticos', titulo: 'Reportes estáticos', detalle: 'Historial y exportación', icono: '▤' },
  { ruta: 'voz', titulo: 'Análisis por voz', detalle: 'Resumen ejecutivo narrado', icono: '◉' },
  { ruta: 'dashboard', titulo: 'Dashboard visual', detalle: 'Indicadores y gráficos', icono: '▥' },
];

export function ReportsLayout() {
  // Solo los reportes estáticos usan el tema claro; voz y dashboard conservan su estilo hasta migrarlos.
  const claro = Boolean(useMatch('/reportes/estaticos'));
  return <main className={claro ? 'reportes-pagina tema-claro reportes-claro' : 'reportes-pagina'}>
    <header className="reportes-titulo">
      {!claro && <span>Mi Red / Inteligencia operativa</span>}
      <h1 className={claro ? 'tc-titulo' : undefined}>Módulo de Reportes</h1>
    </header>
    <div className="reportes-layout"><nav className="reportes-menu" aria-label="Secciones de reportes">
      {secciones.map(seccion => <NavLink key={seccion.ruta} to={seccion.ruta}
        className={({ isActive }) => isActive ? 'activo' : ''}>
        {!claro && <span className="reportes-icono" aria-hidden="true">{seccion.icono}</span>}
        <span><strong>{seccion.titulo}</strong><small>{seccion.detalle}</small></span>
      </NavLink>)}
    </nav><div className="reportes-contenido"><Outlet /></div></div>
  </main>;
}
