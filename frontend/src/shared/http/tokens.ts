/**
 * Almacenamiento de los tokens de sesión.
 * - Sesión mantenida: localStorage (sobrevive al cierre del navegador).
 * - Sesión temporal: sessionStorage (se descarta al cerrar la pestaña o el navegador).
 */
const CLAVES = ['access_token', 'refresh_token'] as const;

export const tokens = {
  acceso: (): string | null => localStorage.getItem('access_token') ?? sessionStorage.getItem('access_token'),
  guardar: (acceso: string, refresco: string, mantenerSesion: boolean) => {
    tokens.limpiar();
    const destino = mantenerSesion ? localStorage : sessionStorage;
    destino.setItem('access_token', acceso);
    destino.setItem('refresh_token', refresco);
  },
  limpiar: () => CLAVES.forEach(clave => { localStorage.removeItem(clave); sessionStorage.removeItem(clave); }),
};
