"""
Extension Manager for Twitter Bot
Handles downloading and installing Chrome extensions for each profile
"""

import os
import logging
import requests
import zipfile
import io
import json
import subprocess
from typing import Optional, List

logger = logging.getLogger('ExtensionManager')


class ExtensionManager:
    """Manages Chrome extensions for browser profiles"""
    
    # Chrome Web Store download URL pattern
    CWS_DOWNLOAD_URL = "https://clients2.google.com/service/update2/crx?response=redirect&prodversion=49.0&acceptformat=crx3&x=id%3D{extension_id}%26installsource%3Dondemand%26uc"
    
    def __init__(self, profile_path: str):
        self.profile_path = profile_path
        self.extensions_dir = os.path.join(profile_path, "extensions")
        self.logger = logging.getLogger(f'ExtensionManager_{os.path.basename(profile_path)}')
        
        # Створюємо папку для розширень
        os.makedirs(self.extensions_dir, exist_ok=True)
    
    def download_crx(self, extension_id: str, output_path: str) -> bool:
        """
        Завантажує .crx файл розширення з Chrome Web Store
        
        Args:
            extension_id: ID розширення з Chrome Web Store
            output_path: Шлях для збереження .crx файлу
            
        Returns:
            True якщо завантаження успішне, False якщо ні
        """
        try:
            # Використовуємо версію Chrome 120 для сумісності
            url = f"https://clients2.google.com/service/update2/crx?response=redirect&prodversion=120.0.6099.28&acceptformat=crx3&x=id%3D{extension_id}%26installsource%3Dondemand%26uc"
            self.logger.info(f"Downloading extension {extension_id} from Chrome Web Store...")
            self.logger.info(f"URL: {url}")
            
            # Використовуємо curl, бо requests чомусь не працює з CWS
            try:
                result = subprocess.run(
                    ['curl', '-L', '-o', output_path, url, '--silent', '--show-error'],
                    capture_output=True,
                    text=True,
                    timeout=60
                )
                
                if result.returncode != 0:
                    self.logger.error(f"curl failed: {result.stderr}")
                    return False
                
                # Перевіряємо чи файл завантажився
                if not os.path.exists(output_path):
                    self.logger.error(f"File not created: {output_path}")
                    return False
                
                file_size = os.path.getsize(output_path)
                if file_size == 0:
                    self.logger.error(f"Downloaded file is empty")
                    return False
                
                self.logger.info(f"Successfully downloaded {file_size} bytes to {output_path}")
                return True
                
            except subprocess.TimeoutExpired:
                self.logger.error(f"Download timeout after 60 seconds")
                return False
            except FileNotFoundError:
                # Якщо curl не знайдено, пробуємо requests
                self.logger.warning("curl not found, falling back to requests")
                
                headers = {
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                    'Accept': '*/*',
                }
                
                response = requests.get(url, headers=headers, timeout=60, allow_redirects=True)
                response.raise_for_status()
                
                if len(response.content) == 0:
                    self.logger.error("Downloaded content is empty")
                    return False
                
                with open(output_path, 'wb') as f:
                    f.write(response.content)
                
                self.logger.info(f"Successfully downloaded {len(response.content)} bytes")
                return True
            
        except Exception as e:
            self.logger.error(f"Failed to download extension {extension_id}: {e}")
            import traceback
            self.logger.error(traceback.format_exc())
            return False
    
    def unpack_crx(self, crx_path: str, output_dir: str) -> bool:
        """
        Розпаковує .crx файл розширення
        
        CRX формат:
        - Magic number: "Cr24" (CRX3) або без magic number (якщо це ZIP)
        - Version (4 bytes)
        - Header data
        - ZIP archive (extension content)
        
        Args:
            crx_path: Шлях до .crx файлу
            output_dir: Директорія для розпакованого розширення
            
        Returns:
            True якщо розпакування успішне, False якщо ні
        """
        try:
            self.logger.info(f"Unpacking CRX file: {crx_path}")
            
            with open(crx_path, 'rb') as f:
                # Читаємо весь файл
                crx_data = f.read()
            
            # Перевіряємо чи це вже ZIP файл
            if crx_data[:4] == b'PK\x03\x04':
                self.logger.info("File is already a ZIP archive, unpacking directly...")
                zip_data = crx_data
            # Перевіряємо магічний номер CRX3
            elif crx_data[:4] == b'Cr24':
                self.logger.info("CRX3 format detected")
                # Знаходимо початок ZIP архіву (шукаємо сигнатуру PK)
                zip_start = crx_data.find(b'PK\x03\x04')
                
                if zip_start == -1:
                    self.logger.error("Could not find ZIP content in CRX file")
                    return False
                
                # Витягуємо ZIP дані
                zip_data = crx_data[zip_start:]
            else:
                self.logger.warning(f"Unknown file format (magic: {crx_data[:4]}), attempting direct ZIP extraction...")
                # Пробуємо знайти ZIP сигнатуру в файлі
                zip_start = crx_data.find(b'PK\x03\x04')
                if zip_start != -1:
                    zip_data = crx_data[zip_start:]
                else:
                    self.logger.error("Could not find ZIP content in file")
                    return False
            
            # Розпаковуємо ZIP
            os.makedirs(output_dir, exist_ok=True)
            
            with zipfile.ZipFile(io.BytesIO(zip_data)) as zip_ref:
                zip_ref.extractall(output_dir)
            
            self.logger.info(f"Successfully unpacked extension to {output_dir}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to unpack CRX file: {e}")
            import traceback
            self.logger.error(traceback.format_exc())
            return False
    
    def install_extension(self, extension_id: str, extension_name: Optional[str] = None) -> Optional[str]:
        """
        Завантажує та встановлює розширення для профілю
        
        Args:
            extension_id: ID розширення з Chrome Web Store
            extension_name: Опціональна назва розширення (для логування)
            
        Returns:
            Шлях до розпакованого розширення або None якщо помилка
        """
        try:
            name = extension_name or extension_id
            self.logger.info(f"Installing extension: {name} ({extension_id})")
            
            # Створюємо папку для цього розширення
            extension_dir = os.path.join(self.extensions_dir, extension_id)
            crx_path = os.path.join(self.extensions_dir, f"{extension_id}.crx")
            
            # Якщо розширення вже встановлено, повертаємо шлях
            if os.path.exists(extension_dir) and os.path.isdir(extension_dir):
                manifest_path = os.path.join(extension_dir, "manifest.json")
                if os.path.exists(manifest_path):
                    self.logger.info(f"Extension already installed at {extension_dir}")
                    return extension_dir
            
            # Завантажуємо CRX
            if not self.download_crx(extension_id, crx_path):
                return None
            
            # Розпаковуємо
            if not self.unpack_crx(crx_path, extension_dir):
                return None
            
            # Видаляємо CRX файл після розпакування
            try:
                os.remove(crx_path)
            except:
                pass
            
            # Перевіряємо що manifest.json існує
            manifest_path = os.path.join(extension_dir, "manifest.json")
            if not os.path.exists(manifest_path):
                self.logger.error(f"manifest.json not found in unpacked extension")
                return None
            
            self.logger.info(f"✅ Successfully installed extension: {name}")
            return extension_dir
            
        except Exception as e:
            self.logger.error(f"Failed to install extension {extension_id}: {e}")
            return None
    
    def install_multiple_extensions(self, extension_configs: List[dict]) -> List[str]:
        """
        Встановлює декілька розширень
        
        Args:
            extension_configs: Список конфігурацій розширень
                [{"id": "abc123", "name": "Extension Name"}, ...]
        
        Returns:
            Список шляхів до встановлених розширень
        """
        installed_paths = []
        
        for config in extension_configs:
            extension_id = config.get("id")
            extension_name = config.get("name", extension_id)
            
            if not extension_id:
                self.logger.warning("Extension config missing 'id' field, skipping")
                continue
            
            extension_path = self.install_extension(extension_id, extension_name)
            if extension_path:
                installed_paths.append(extension_path)
        
        return installed_paths
    
    def get_installed_extensions(self) -> List[str]:
        """
        Повертає список шляхів до всіх встановлених розширень
        
        Returns:
            Список шляхів до директорій розширень
        """
        installed = []
        
        if not os.path.exists(self.extensions_dir):
            return installed
        
        for item in os.listdir(self.extensions_dir):
            item_path = os.path.join(self.extensions_dir, item)
            
            # Перевіряємо що це директорія з manifest.json
            if os.path.isdir(item_path):
                manifest_path = os.path.join(item_path, "manifest.json")
                if os.path.exists(manifest_path):
                    installed.append(item_path)
        
        return installed
    
    def clear_extensions(self):
        """Видаляє всі встановлені розширення"""
        try:
            if os.path.exists(self.extensions_dir):
                import shutil
                shutil.rmtree(self.extensions_dir)
                os.makedirs(self.extensions_dir, exist_ok=True)
                self.logger.info("Cleared all extensions")
        except Exception as e:
            self.logger.error(f"Failed to clear extensions: {e}")


def get_extension_manager(profile_path: str) -> ExtensionManager:
    """
    Factory function для створення ExtensionManager
    
    Args:
        profile_path: Шлях до профілю
    
    Returns:
        Екземпляр ExtensionManager
    """
    return ExtensionManager(profile_path)
