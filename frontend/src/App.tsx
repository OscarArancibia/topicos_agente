import React from 'react';
import { BrowserRouter } from 'react-router-dom';
import { AuthProvider } from '@/modules/autenticacion/context/AuthContext';
import { AgenteProvider } from '@/modules/agente/context/AgenteContext';
import { Navbar } from '@/shared/components/Navbar';
import { AppRouter } from '@/routes/AppRouter';

export const App: React.FC = () => {
  return (
    <BrowserRouter>
      <AuthProvider>
        {/* Por encima de las rutas: el chat del asistente sobrevive al cambiar de vista. */}
        <AgenteProvider>
        <div style={{ display: 'flex', flexDirection: 'column', minHeight: '100vh' }}>
          <Navbar />
          <main style={{ flex: 1 }}>
            <AppRouter />
          </main>
        </div>
        </AgenteProvider>
      </AuthProvider>
    </BrowserRouter>
  );
};

export default App;
