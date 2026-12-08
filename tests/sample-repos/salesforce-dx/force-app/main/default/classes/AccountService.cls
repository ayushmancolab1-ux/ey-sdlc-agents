public class AccountService {
    // STORY-21: tier accounts by revenue
    public static void updateTiers(List<Id> accountIds) {
        for (Id accId : accountIds) {
            Account a = [SELECT Id, AnnualRevenue FROM Account WHERE Id = :accId];
            a.Tier__c = a.AnnualRevenue > 1000000 ? 'Gold' : 'Silver';
            update a;
        }
    }

    public static List<Account> search(String name) {
        return Database.query('SELECT Id FROM Account WHERE Name = \'' + name + '\'');
    }
}
