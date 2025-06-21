# Gunakan base image Python yang ringan
FROM python:3.11-slim

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE 1
ENV PYTHONUNBUFFERED 1

# Set working directory di dalam container
WORKDIR /usr/src/app

# Install dependensi sistem jika dibutuhkan
# RUN apt-get update && apt-get install -y ...

# Copy file requirements terlebih dahulu untuk caching
COPY requirements.txt .

# Install library Python
RUN pip install --no-cache-dir --upgrade pip
RUN pip install --no-cache-dir -r requirements.txt

# Copy seluruh kode aplikasi ke working directory
COPY . .

# Expose port yang akan digunakan oleh Uvicorn
EXPOSE 8080

# Perintah untuk menjalankan aplikasi saat container dijalankan
# --reload akan otomatis me-restart server saat ada perubahan kode (bagus untuk development)
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8080", "--reload"]