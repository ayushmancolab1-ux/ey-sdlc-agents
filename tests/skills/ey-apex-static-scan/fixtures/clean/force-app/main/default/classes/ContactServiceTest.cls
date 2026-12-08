@isTest
private class ContactServiceTest {
    @isTest
    static void touchesContacts() {
        Contact c = new Contact(LastName = 'Test');
        insert c;
        ContactService.touch(new List<Contact>{ c });
        Assert.areEqual(1, [SELECT COUNT() FROM Contact]);
    }
}
