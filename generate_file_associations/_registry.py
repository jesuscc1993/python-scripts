import winreg

from mtlogger import logger

HKEY_NAMES = {
  winreg.HKEY_CLASSES_ROOT: 'HKEY_CLASSES_ROOT',
  winreg.HKEY_CURRENT_CONFIG: 'HKEY_CURRENT_CONFIG',
  winreg.HKEY_CURRENT_USER: 'HKEY_CURRENT_USER',
  winreg.HKEY_LOCAL_MACHINE: 'HKEY_LOCAL_MACHINE',
  winreg.HKEY_USERS: 'HKEY_USERS',
}


def add_registry_entry(
  root: int,
  path: str,
  name: str,
  value: str,
):
  try:
    with winreg.CreateKey(root, path) as key:
      winreg.SetValueEx(key, name, 0, winreg.REG_SZ, value)
      logger.success(
        f'Set registry key "{get_registry_key(root, path, name)}" with value "{value}"'
      )
  except Exception as ex:
    logger.exception(
      f'Could not add registry entry for "{get_registry_key(root, path)}":\n{ex}'
    )


def delete_registry_entry(
  root: int,
  path: str,
  name: str | None = None,
):
  try:
    if not name:
      delete_key_recursively(root, path)
      logger.success(f'Deleted registry key: "{get_registry_key(root, path)}"')
    else:
      with winreg.OpenKey(root, path, 0, winreg.KEY_SET_VALUE) as key:
        winreg.DeleteValue(key, name)
        logger.success(
          f'Deleted registry value: "{get_registry_key(root, path, name)}"'
        )
  except FileNotFoundError:
    logger.warn(
      f'Could not find registry entry "{get_registry_key(root, path, name)}"'
    )
  except Exception as ex:
    logger.exception(
      f'Could not delete registry entry "{get_registry_key(root, path)}":\n{ex}'
    )


def delete_key_recursively(root: int, path: str) -> None:
  with winreg.OpenKey(root, path, 0, winreg.KEY_READ) as key:
    while True:
      try:
        sub_key_name = winreg.EnumKey(key, 0)
      except OSError:
        break
      delete_key_recursively(root, f'{path}\\{sub_key_name}')

  winreg.DeleteKey(root, path)


def get_registry_value(
  root: int,
  path: str,
  name: str,
):
  try:
    with winreg.OpenKey(root, path) as key:
      return winreg.QueryValueEx(key, name)[0]
  except FileNotFoundError:
    return None
  except Exception as ex:
    logger.exception(
      f'Could not get value for registry entry "{get_registry_key(root, path, name)}":\n{ex}'
    )
    return None


def get_registry_key(
  root: int,
  path: str,
  name: str | None = None,
):
  root_name = HKEY_NAMES.get(root, str(root))
  return f'{root_name}\\{path}' + (f'\\{name}' if name else '')
