import { THEME_BOOT_SCRIPT } from '@/lib/theme/theme-script';

export default function ThemeScript() {
  return <script dangerouslySetInnerHTML={{ __html: THEME_BOOT_SCRIPT }} />;
}
