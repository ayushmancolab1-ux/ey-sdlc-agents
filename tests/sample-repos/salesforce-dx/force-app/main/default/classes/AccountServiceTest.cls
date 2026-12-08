@isTest
private class AccountServiceTest {
    // STORY-21
    @isTest
    static void tiersGold() {
        Account a = new Account(Name = 'Test', AnnualRevenue = 2000000);
        insert a;
        Test.startTest();
        AccountService.updateTiers(new List<Id>{ a.Id });
        Test.stopTest();
        System.assertEquals('Gold', [SELECT Tier__c FROM Account WHERE Id = :a.Id].Tier__c);
    }
}
