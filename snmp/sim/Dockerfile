FROM python:3.11-alpine
RUN pip install --no-cache-dir 'pyasn1==0.4.8' 'pysnmp==4.4.12'
COPY agent.py /agent.py
EXPOSE 161/udp
CMD ["python", "/agent.py"]
