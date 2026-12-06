FROM odoo:19.0

USER root
COPY requirements.txt /tmp/grcbit-requirements.txt
RUN pip3 install --no-cache-dir --break-system-packages -r /tmp/grcbit-requirements.txt \
    && rm /tmp/grcbit-requirements.txt

USER odoo
