from RoleModels import RoleModel
from PermissionModel import PermissionModel


class RoleController:
    def __init__(self):
        self.role_db = RoleModel()
        self.permission_db = PermissionModel()
    {}
    # READ
    def getRoles(self):
        return self.role_db.fetchRoles()
    
    def get_id_role(self, role_id):
        return self.role_db.fetchRolebyId(role_id)
    
    
    def get_role_permissions(self, role_id):
        return self.role_db.get_permissions_by_role(role_id)
    
    # CREATE
    def addRole(self, role_name):
        return self.role_db.insertRole(role_name)
    
    # UPDATE
    def update_role(self, role_id, role_name):
        return self.role_db.updateRole(role_id, role_name)
    
    def update_role_permissions(self, role_id, permission_ids):
        self.role_db.clear_role_permissions(role_id)
        
        # Assign new permissions
        for perm_id in permission_ids:
            self.role_db.assign_permission_to_role(role_id, perm_id)
        
        return True
    
    # DELETE
    def delete_Role(self, role_id):
        return self.role_db.deleteRole(role_id)