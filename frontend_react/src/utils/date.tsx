import { format, isToday, isYesterday, differenceInCalendarDays } from 'date-fns';

export const formatDateLabel = (timestamp: number) => {
  const date = new Date(timestamp * 1000);
  if (isToday(date)) return "Today";
  if (isYesterday(date)) return "Yesterday";

  const daysDiff = differenceInCalendarDays(new Date(), date);
  if (daysDiff < 7) return format(date, 'EEEE');
  return format(date, 'd MMMM yyyy');
};

export const formatTime = (timestamp?: string): string => {
  try {
    if (!timestamp) return '';
    const date = new Date(parseInt(timestamp, 10) * 1000);
    return format(date, 'HH:mm');
  } catch {
    return '';
  }
};
