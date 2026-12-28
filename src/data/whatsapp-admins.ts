export interface WhatsAppAdmin {
  id: number;
  name: string;
  initials: string;
  role: string;
  phoneDisplay: string;
  /** International format without +, spaces, or hyphens */
  phone: string;
  defaultMessage: string;
}

/**
 * Single Source of Truth for all WhatsApp admin contacts.
 * Notification badge count and popup list both derive directly from this array.
 */
export const adminWhatsApp: WhatsAppAdmin[] = [
  {
    id: 1,
    name: 'Mas Otello',
    initials: 'MO',
    role: 'Konsultasi Teknis & Proyek B2B',
    phoneDisplay: '0821-5724-9454',
    phone: '6282157249454',
    defaultMessage:
      'Halo Mas Otello (Griya Alfath), saya ingin konsultasi kebutuhan material dan jasa pemasangan plafon untuk hunian/proyek saya.',
  },
  {
    id: 2,
    name: 'Mbak Evita',
    initials: 'ME',
    role: 'Administrasi, Harga & Survei',
    phoneDisplay: '0821-3451-6288',
    phone: '6282134516288',
    defaultMessage:
      'Halo Mbak Evita (Griya Alfath), saya ingin menanyakan informasi harga material, stok barang, atau jadwal survei lokasi.',
  },
];

export const totalAdmin = adminWhatsApp.length;

export function buildWaUrl(phone: string, message?: string): string {
  const cleanPhone = phone.replace(/[^0-9]/g, '');
  if (!message) {
    return `https://wa.me/${cleanPhone}`;
  }
  return `https://wa.me/${cleanPhone}?text=${encodeURIComponent(message)}`;
}
