import imageCompression from 'browser-image-compression';

export async function compressImage(file: File): Promise<{ dataUrl: string; blob: Blob; size: number }> {
  const options = {
    maxSizeMB: 2,
    maxWidthOrHeight: 1920,
    useWebWorker: true,
    initialQuality: 0.85,
  };
  const blob = await imageCompression(file, options);
  const dataUrl = await imageCompression.getDataUrlFromFile(blob as File);
  return { dataUrl, blob, size: blob.size };
}
