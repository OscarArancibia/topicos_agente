import React, { useEffect, useState } from 'react';
import { Link, NavLink, useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from '@/modules/autenticacion/hooks/useAuth';
import { LogoNetFlow } from './LogoNetFlow';
import '../styles/tema-claro.css';
import '../styles/navbar.css';

const ENLACES = [
  { ruta: '/tickets', titulo: 'Tickets' },
  { ruta: '/dispositivos', titulo: 'Dispositivos' },
  { ruta: '/reportes', titulo: 'Reportes' },
  { ruta: '/nlp', titulo: 'NLP' },
  { ruta: '/logs', titulo: 'Logs' },
  { ruta: '/agente', titulo: 'Agente' },
];

export const Navbar: React.FC = () => {
  const { user, isAuthenticated, logout } = useAuth();
  const navigate = useNavigate();
  const { pathname } = useLocation();
  const [abierto, cambiarAbierto] = useState(false);

  // Al navegar se cierra el menú móvil
  useEffect(() => { cambiarAbierto(false); }, [pathname]);

  const cerrarSesion = () => {
    logout();
    navigate('/login');
  };

  return (
    <header className={`tc-tokens barra-nav${abierto ? ' abierto' : ''}`}>
      <Link to={isAuthenticated ? '/tickets' : '/login'} className="barra-nav-logo">
        <LogoNetFlow />
      </Link>

      {isAuthenticated ? <>
        <button type="button" className="barra-nav-menu" aria-expanded={abierto} aria-controls="barra-nav-panel"
          aria-label={abierto ? 'Cerrar menú' : 'Abrir menú'} onClick={() => cambiarAbierto(v => !v)}>
          <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true">
            {abierto ? <path d="M6 6l12 12M18 6 6 18" /> : <path d="M4 7h16M4 12h16M4 17h16" />}
          </svg>
        </button>
        <div id="barra-nav-panel" className="barra-nav-panel">
          <nav aria-label="Navegación principal" className="barra-nav-enlaces">
            {ENLACES.map(e => <NavLink key={e.ruta} to={e.ruta} className={({ isActive }) => isActive ? 'activo' : undefined}>{e.titulo}</NavLink>)}
          </nav>
          <div className="barra-nav-usuario">
            <span>{user?.username} ({user?.role})</span>
            <button type="button" className="barra-nav-salir" onClick={cerrarSesion}>Cerrar Sesión</button>
          </div>
        </div>
      </> : pathname === '/login'
        ? <span className="barra-nav-contexto">Mi Red · Operaciones</span>
        : <Link to="/login" className="barra-nav-entrar">Iniciar Sesión</Link>}
    </header>
  );
};
