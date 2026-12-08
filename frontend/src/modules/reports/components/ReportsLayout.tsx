import { NavLink, Outlet } from 'react-router-dom';
import '@/shared/styles/tema-claro.css';
import '../styles/reportes.css';

const secciones = [
  { ruta: 'estaticos', titulo: 'Reportes estáticos', detalle: 'Historial y exportación' },
  { ruta: 'voz', titulo: 'Análisis por voz', detalle: 'Resumen ejecutivo narrado' },
  { ruta: 'dashboard', titulo: 'Dashboard visual', detalle: 'Indicadores y gráficos' },
];

export function ReportsLayout() {
  return <main className="reportes-pagina tema-claro">
    <header className="reportes-titulo">
      <span className="tc-eyebrow">Mi Red / Inteligencia Operativa</span>
      <h1 className="tc-titulo">Módulo de Reportes</h1>
    </header>
    <div className="reportes-layout">
      <nav className="reportes-menu" aria-label="Vistas del módulo de reportes">
        {secciones.map(seccion => <NavLink key={seccion.ruta} to={seccion.ruta}
          className={({ isActive }) => isActive ? 'activo' : ''}>
          <strong>{seccion.titulo}</strong><small>{seccion.detalle}</small>
        </NavLink>)}
      </nav>
      <div className="reportes-contenido"><Outlet /></div>
    </div>
  </main>;
}
