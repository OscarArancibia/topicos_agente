import { useContext } from 'react';
import { AgenteContext, AgenteContextType } from '../context/AgenteContext';

export const useAgenteChat = (): AgenteContextType => {
  const context = useContext(AgenteContext);
  if (!context) {
    throw new Error('useAgenteChat must be used within an AgenteProvider');
  }
  return context;
};
