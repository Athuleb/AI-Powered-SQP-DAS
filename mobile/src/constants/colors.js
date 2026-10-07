// Single source of truth for every colour used in the app.

export const colors = {
  primary: '#0B4F9F',
  primaryDark: '#083B78',
  primaryLight: '#E7EFF9',

  background: '#F2F4F7',
  surface: '#FFFFFF',
  surfaceMuted: '#F7F8FA',
  border: '#DCE1E8',
  divider: '#E8ECF1',

  textPrimary: '#18222E',
  textSecondary: '#556170',
  textMuted: '#7B8594',
  textOnPrimary: '#FFFFFF',
  textOnPrimaryMuted: '#C5D6EC',

  success: '#1B7F3B',
  successLight: '#E4F4E9',
  warning: '#9A5B00',
  warningLight: '#FFF1D6',
  orange: '#B54708',
  orangeLight: '#FDEBDD',
  error: '#B3261E',
  errorLight: '#FBE5E3',
  info: '#0B6B9E',
  infoLight: '#E2F1F9',
  neutral: '#5F6B7A',
  neutralLight: '#EDF0F4',

  overlay: 'rgba(24, 34, 46, 0.5)',
};

// Foreground / background pairs used by badges, icon chips and notices.
export const tones = {
  primary: { fg: colors.primary, bg: colors.primaryLight },
  success: { fg: colors.success, bg: colors.successLight },
  warning: { fg: colors.warning, bg: colors.warningLight },
  orange: { fg: colors.orange, bg: colors.orangeLight },
  error: { fg: colors.error, bg: colors.errorLight },
  info: { fg: colors.info, bg: colors.infoLight },
  neutral: { fg: colors.neutral, bg: colors.neutralLight },
};
