from PermissionModel import PermissionModel
import session


class PermissionController:
    def __init__(self):
        self.permission_model = PermissionModel()
    
    def fetchPermission(self):
        return self.permission_model.get_all_permissions()
    
    def check_user_permission(self, permission_name):
        try:
            permission = session.user_permissions or []
            return permission_name in permission
        except:
            return False
    
    def has_permission(self, permission_name):
        return self.check_user_permission(permission_name)