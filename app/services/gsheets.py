"""
Servicio de Google Sheets - Sincronización de citas y datos.
"""
import os
from typing import List, Optional
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

# Variables globales para las librerías de Google
gspread = None
ServiceAccountCredentials = None


def _cargar_dependencias():
    """Carga las dependencias de Google de forma lazy."""
    global gspread, ServiceAccountCredentials
    
    if gspread is None:
        try:
            import gspread as gs
            from oauth2client.service_account import ServiceAccountCredentials as SAC
            gspread = gs
            ServiceAccountCredentials = SAC
        except ImportError:
            print("⚠️ gspread o oauth2client no instalados.")
            return False
    return True


class GoogleSheetsService:
    """
    Servicio para sincronizar datos con Google Sheets.
    Usado para mantener un registro de citas accesible al equipo.
    """
    
    def __init__(self):
        self.credentials_path = os.getenv(
            "GOOGLE_CREDENTIALS_PATH", 
            "./credentials/google_credentials.json"
        )
        self.spreadsheet_id = os.getenv("GOOGLE_SPREADSHEET_ID")
        self.client = None
        self.sheet = None
        
    def _conectar(self) -> bool:
        """
        Establece conexión con Google Sheets.
        
        Returns:
            True si la conexión fue exitosa
        """
        if not _cargar_dependencias():
            return False
            
        if not os.path.exists(self.credentials_path):
            print(f"⚠️ Archivo de credenciales no encontrado: {self.credentials_path}")
            return False
        
        if not self.spreadsheet_id:
            print("⚠️ GOOGLE_SPREADSHEET_ID no configurado")
            return False
        
        try:
            scope = [
                "https://spreadsheets.google.com/feeds",
                "https://www.googleapis.com/auth/drive"
            ]
            
            creds = ServiceAccountCredentials.from_json_keyfile_name(
                self.credentials_path, 
                scope
            )
            self.client = gspread.authorize(creds)
            self.sheet = self.client.open_by_key(self.spreadsheet_id)
            
            return True
            
        except Exception as e:
            print(f"❌ Error al conectar con Google Sheets: {e}")
            return False
    
    async def agregar_cita(
        self,
        nombre_cliente: str,
        telefono: str,
        fecha_hora: datetime,
        tipo_licencia: Optional[str] = None,
        notas: Optional[str] = None
    ) -> dict:
        """
        Agrega una cita a la hoja de citas.
        
        Args:
            nombre_cliente: Nombre del cliente
            telefono: Teléfono de contacto
            fecha_hora: Fecha y hora de la cita
            tipo_licencia: Tipo de licencia de interés
            notas: Notas adicionales
            
        Returns:
            dict con success y mensaje
        """
        if not self._conectar():
            return {
                "success": False, 
                "error": "No se pudo conectar con Google Sheets"
            }
        
        try:
            # Buscar o crear la hoja "Citas"
            try:
                worksheet = self.sheet.worksheet("Citas")
            except gspread.exceptions.WorksheetNotFound:
                worksheet = self.sheet.add_worksheet(title="Citas", rows=1000, cols=10)
                # Agregar encabezados
                worksheet.append_row([
                    "ID Cita",
                    "Fecha y Hora",
                    "Nombre Cliente",
                    "Telefono",
                    "Curso de Interes",
                    "Estado",
                    "Dia Agendamiento"
                ])
            
            # Agregar la nueva cita
            # Generar ID único para la cita
            import uuid
            id_cita = str(uuid.uuid4())[:8].upper()
            
            # Calcular día de agendamiento (cuántos días desde hoy)
            dias_hasta_cita = (fecha_hora.date() - datetime.now().date()).days
            dia_agendamiento = f"En {dias_hasta_cita} días" if dias_hasta_cita > 0 else "Hoy"
            
            fila = [
                id_cita,
                fecha_hora.strftime("%Y-%m-%d %H:%M"),  # Fecha y Hora combinadas
                nombre_cliente or "Sin nombre",
                telefono,
                tipo_licencia or "No especificada",
                "Agendada",
                dia_agendamiento
            ]
            
            worksheet.append_row(fila)
            
            return {
                "success": True,
                "message": "Cita agregada a Google Sheets"
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    async def agregar_lead(
        self,
        nombre: str,
        telefono: str,
        tipo_licencia: Optional[str] = None,
        estado_embudo: str = "frio",
        fuente: str = "WhatsApp Bot"
    ) -> dict:
        """
        Agrega un lead a la hoja de CRM.
        
        Args:
            nombre: Nombre del cliente
            telefono: Teléfono
            tipo_licencia: Tipo de licencia de interés
            estado_embudo: Estado actual en el embudo
            fuente: De dónde vino el lead
        """
        if not self._conectar():
            return {"success": False, "error": "No se pudo conectar"}
        
        try:
            # Buscar o crear la hoja "Leads"
            try:
                worksheet = self.sheet.worksheet("Leads")
            except gspread.exceptions.WorksheetNotFound:
                worksheet = self.sheet.add_worksheet(title="Leads", rows=1000, cols=10)
                worksheet.append_row([
                    "Fecha",
                    "Nombre",
                    "Teléfono",
                    "Tipo Licencia",
                    "Estado",
                    "Fuente",
                    "Última Interacción"
                ])
            
            fila = [
                datetime.now().strftime("%Y-%m-%d %H:%M"),
                nombre or "Sin nombre",
                telefono,
                tipo_licencia or "No especificada",
                estado_embudo,
                fuente,
                datetime.now().strftime("%Y-%m-%d %H:%M")
            ]
            
            worksheet.append_row(fila)
            
            return {"success": True, "message": "Lead agregado"}
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def actualizar_estado_cita(
        self,
        telefono: str,
        nuevo_estado: str
    ) -> dict:
        """
        Actualiza el estado de una cita por teléfono.
        
        Args:
            telefono: Teléfono del cliente
            nuevo_estado: Nuevo estado (matriculado, no_asistio, etc.)
        """
        if not self._conectar():
            return {"success": False, "error": "No se pudo conectar"}
        
        try:
            worksheet = self.sheet.worksheet("Citas")
            
            # Buscar la fila por teléfono
            celdas = worksheet.findall(telefono)
            
            if not celdas:
                return {"success": False, "error": "Cita no encontrada"}
            
            # Actualizar la última coincidencia (cita más reciente)
            ultima_celda = celdas[-1]
            fila = ultima_celda.row
            
            # La columna de estado es la 6 (ajustado por nuevo formato)
            worksheet.update_cell(fila, 6, nuevo_estado)
            
            return {"success": True, "message": "Estado actualizado"}
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def obtener_citas_del_dia(self, fecha: Optional[datetime] = None) -> List[dict]:
        """
        Obtiene todas las citas de un día específico.
        
        Args:
            fecha: Fecha a consultar (default: hoy)
            
        Returns:
            Lista de citas
        """
        if not self._conectar():
            return []
        
        fecha = fecha or datetime.now()
        fecha_str = fecha.strftime("%Y-%m-%d")
        
        try:
            worksheet = self.sheet.worksheet("Citas")
            registros = worksheet.get_all_records()
            
            citas_del_dia = [
                r for r in registros 
                if r.get("Fecha Cita") == fecha_str
            ]
            
            return citas_del_dia
            
        except Exception as e:
            print(f"Error al obtener citas: {e}")
            return []


# Instancia global del servicio
gsheets_service = GoogleSheetsService()
