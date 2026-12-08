import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../hooks/useAuth';
import { IconoCandado, IconoEntrar, IconoEscudo, IconoInfo, IconoOjo, IconoUsuario, IconoVerificado } from './IconosLogin';
import '@/shared/styles/tema-claro.css';
import '../styles/login.css';

const MODULOS = ['Tickets', 'Reportes', 'NLP', 'Logs', 'Agente'];
const PERFILES = [
  { id: 'admin', titulo: 'Administrador (ADMIN)', ejemplo: 'ej. superadmin' },
  { id: 'agente', titulo: 'Agente de Soporte', ejemplo: 'ej. carlos.mendez' },
] as const;
type Perfil = typeof PERFILES[number]['id'];

const AVISOS = {
  recuperar: 'Para restablecer tu contraseña, contacta al administrador del sistema.',
  sso: 'El acceso corporativo SSO no está habilitado en este entorno. Ingresa con tu usuario y contraseña.',
};

export const LoginForm: React.FC = () => {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [perfil, cambiarPerfil] = useState<Perfil>('admin');
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [verClave, cambiarVerClave] = useState(false);
  const [mantener, cambiarMantener] = useState(true);
  const [aviso, cambiarAviso] = useState<keyof typeof AVISOS | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const seguro = window.location.protocol === 'https:';

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    cambiarAviso(null);
    setSubmitting(true);
    try {
      await login({ username: username.trim(), password }, mantener);
      navigate('/tickets');
    } catch (err: any) {
      setError(err?.response?.data?.error?.message || 'Error al iniciar sesión.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="tema-claro login-pagina">
      <div className="login-velo" aria-hidden="true" />
      <div className="login-contenido">
        <section className="login-tarjeta" aria-labelledby="login-titulo">
          <header className="login-cabecera">
            <span className="login-emblema"><IconoEscudo /></span>
            <h1 id="login-titulo" className="tc-titulo">Acceso al Sistema</h1>
            <p className="tc-texto-sec">Ingresa tus credenciales para operar Tickets, Reportes, NLP, Logs y Agente.</p>
          </header>

          <div className="login-perfiles" role="tablist" aria-label="Perfil de acceso">
            {PERFILES.map(p => <button key={p.id} type="button" role="tab" aria-selected={perfil === p.id}
              onClick={() => cambiarPerfil(p.id)}>{p.titulo}</button>)}
          </div>

          {error && <p className="tc-alerta" role="alert">{error}</p>}

          <form className="login-formulario" onSubmit={handleSubmit}>
            <div className="login-campo">
              <label className="tc-etiqueta" htmlFor="login-usuario">Usuario o correo corporativo</label>
              <div className="login-control">
                <IconoUsuario />
                <input id="login-usuario" className="tc-campo" type="text" autoComplete="username"
                  placeholder={PERFILES.find(p => p.id === perfil)?.ejemplo}
                  value={username} onChange={e => setUsername(e.target.value)} required autoFocus />
              </div>
            </div>
            <div className="login-campo">
              <div className="login-fila">
                <label className="tc-etiqueta" htmlFor="login-clave">Contraseña</label>
                <button type="button" className="login-enlace" onClick={() => cambiarAviso('recuperar')}>¿Olvidaste tu contraseña?</button>
              </div>
              <div className="login-control">
                <IconoCandado />
                <input id="login-clave" className="tc-campo login-clave" type={verClave ? 'text' : 'password'} autoComplete="current-password"
                  value={password} onChange={e => setPassword(e.target.value)} required />
                <button type="button" className="login-ver" onClick={() => cambiarVerClave(v => !v)}
                  aria-label={verClave ? 'Ocultar contraseña' : 'Mostrar contraseña'} aria-pressed={verClave}>
                  <IconoOjo tachado={verClave} />
                </button>
              </div>
            </div>
            <div className="login-fila">
              <label className="login-mantener">
                <input type="checkbox" checked={mantener} onChange={e => cambiarMantener(e.target.checked)} />
                <span className="tc-pequeno tc-texto-sec">Mantener sesión activa</span>
              </label>
              <span className="tc-mono tc-texto-sec" title={seguro ? 'Conexión cifrada' : 'Conexión sin cifrar (entorno local)'}>
                {seguro ? 'HTTPS · TLS' : 'HTTP local'}</span>
            </div>
            <button type="submit" className="tc-boton tc-boton-primario login-enviar" disabled={submitting}>
              {submitting ? <span className="tc-spinner" aria-hidden="true" /> : <IconoEntrar />}
              {submitting ? 'Ingresando…' : 'Ingresar al Sistema'}
            </button>
          </form>

          {aviso && <p className="login-aviso" role="status"><IconoInfo />{AVISOS[aviso]}</p>}

          <div className="login-separador"><span className="tc-pequeno tc-texto-sec">o continúa con</span></div>
          <button type="button" className="tc-boton login-sso" onClick={() => cambiarAviso('sso')}>
            <IconoVerificado />Acceso corporativo SSO
          </button>
        </section>

        <p className="login-modulos tc-mono" aria-label="Módulos disponibles">
          {MODULOS.map((m, i) => <React.Fragment key={m}>{i > 0 && <span aria-hidden="true">·</span>}<span>{m}</span></React.Fragment>)}
        </p>
      </div>
    </div>
  );
};
