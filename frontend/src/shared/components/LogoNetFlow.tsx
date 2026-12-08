import isotipo from '@/assets/netflow-isotipo.png';

/** Logotipo de NetFlow: isotipo oficial + nombre de la aplicación. */
export function LogoNetFlow() {
  return <span className="logo-netflow">
    <img src={isotipo} alt="" width={50} height={40} />
    <span>NetFlow</span>
  </span>;
}
