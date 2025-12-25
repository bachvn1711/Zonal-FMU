# ============================================
# Base image
# ============================================
FROM python:3.10-slim

# ============================================
# System dependencies
# ============================================
RUN apt-get update && apt-get install -y --no-install-recommends \
    git \
    iproute2 \
    iputils-ping \
    can-utils \
    libxml2 \
    libzip4 \
    unzip \
    && rm -rf /var/lib/apt/lists/*

# ============================================
# Enable SocketCAN + vcan0
# ============================================
RUN modprobe can && modprobe can_raw && modprobe vcan || true
RUN echo "auto vcan0" >> /etc/network/interfaces \
    && echo "iface vcan0 inet manual" >> /etc/network/interfaces \
    && echo "    pre-up ip link add vcan0 type vcan" >> /etc/network/interfaces \
    && echo "    up ip link set vcan0 up" >> /etc/network/interfaces

# Create vcan0 at runtime also (fallback)
CMD ip link add vcan0 type vcan 2>/dev/null || true \
    && ip link set vcan0 up || true

# ============================================
# Install Python Dependencies
# ============================================
COPY requirements.txt /tmp/
RUN pip install --no-cache-dir -r /tmp/requirements.txt

# ============================================
# Copy your application
# ============================================
WORKDIR /app

# Copy FMU files
COPY Airbag_ECU/SiL_Specific/vECU_Airbag.fmu Airbag_ECU/SiL_Specific/
COPY Airbag_ECU/SiL_Specific/vSensor.fmu Airbag_ECU/SiL_Specific/

# Copy source code
COPY . .

# ============================================
# Run script
# ============================================
CMD ["python", "cosim_vcan.py"]
