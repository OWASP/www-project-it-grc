FROM odoo:19.0

USER root
COPY requirements.txt /tmp/grcbit-requirements.txt
RUN pip3 install --no-cache-dir --break-system-packages -r /tmp/grcbit-requirements.txt \
    && rm /tmp/grcbit-requirements.txt

COPY grcbit_base /mnt/extra-addons/grcbit_base
COPY grcbit_risk_management /mnt/extra-addons/grcbit_risk_management
COPY grcbit_iso27001 /mnt/extra-addons/grcbit_iso27001
COPY grcbit_compliance /mnt/extra-addons/grcbit_compliance
COPY grcbit_dashboard /mnt/extra-addons/grcbit_dashboard
COPY grcbit_ai /mnt/extra-addons/grcbit_ai
USER odoo
